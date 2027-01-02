#!/usr/bin/env Rscript
# Usage: Rscript --vanilla render.R job.json output-directory [--reopen]
# A reopen audit only loads the trusted local RDS created by this program.
args <- commandArgs(trailingOnly=TRUE)
if(!(length(args)%in%2:3)) stop("Expected job.json output-directory [--reopen]")
basefile <- sub("^--file=","",grep("^--file=",commandArgs(FALSE),value=TRUE)[1])
here <- dirname(normalizePath(basefile,winslash="/",mustWork=TRUE))
jobpath <- normalizePath(args[1],winslash="/",mustWork=TRUE)
out <- args[2]
reopen <- length(args)==3 && args[3]=="--reopen"
if(length(args)==3 && !reopen) stop("Unknown argument")
if(!reopen) dir.create(out,showWarnings=FALSE,recursive=TRUE)
out <- normalizePath(out,winslash="/",mustWork=TRUE)
options(encoding="UTF-8",digits=16,stringsAsFactors=FALSE,warn=1)
if(.Platform$OS.type=="windows" && !l10n_info()[["UTF-8"]]) Sys.setlocale("LC_CTYPE",".UTF-8")
if(nzchar(Sys.getenv("BFW_R_LIB"))) .libPaths(c(strsplit(Sys.getenv("BFW_R_LIB"),.Platform$path.sep,fixed=TRUE)[[1]],.libPaths()))
suppressPackageStartupMessages({library(ggplot2);library(grid)})
source(file.path(here,"common.R"),encoding="UTF-8")
source(file.path(here,"text.R"),encoding="UTF-8")
source(file.path(here,"readback.R"),encoding="UTF-8")
job <- jsonlite::read_json(jobpath,simplifyVector=TRUE)
family <- job$family
view <- job$view
o <- job$data
allowed <- list(column=c("mean_sd","median_range"),paired=c("slope","difference"),
                grouped=c("bars","interaction","contrast"),trajectory=c("individual","mean","delta"),
                dose=c("curves","response"),identity="classes",feature="signal",markers="dots",
                composition=c("counts","share"),volcano="effect",cluster=c("rows","columns"),
                survival=c("km","risk"),forest="wilson",roc="curve")
check(length(view)==1 && view %in% allowed[[family]],"Unsupported R view")
module <- if(family %in% names(allowed)[1:5])"experiment.R" else if(family %in% names(allowed)[6:11])"omics.R" else "outcome.R"
source(file.path(here,module),encoding="UTF-8")
if(family=="cluster") source(file.path(here,"heat.R"),encoding="UTF-8")
table_path <- resolve_path(job$table %||% job$files$table)
colours <- groups <- pal <- character()
W <- H <- dpi <- fs <- axisw <- lw <- dot <- xl <- yl <- NULL
seurat_slot <- NULL
init_spec()
target <- function(name) file.path(out,name)
device <- function(fmt,p,info) {
  path <- target(paste0("figure.",fmt))
  switch(fmt,
    svg=svglite::svglite(path,width=W/25.4,height=H/25.4,bg="white",standalone=TRUE),
    pdf=grDevices::cairo_pdf(path,width=W/25.4,height=H/25.4,bg="white",family="Arial",fallback_resolution=dpi),
    png=ragg::agg_png(path,width=W,height=H,units="mm",res=dpi,background="white"))
  on.exit(grDevices::dev.off())
  draw_native(p,info)
  invisible(NULL)
}
lock <- function() {
  pk <- c("ggplot2","digest","jsonlite","systemfonts","svglite","ragg","scales",
          if(family=="survival") c("survival","patchwork"),
          if(family=="cluster") c("ComplexHeatmap","circlize"),
          if(family %in% c("identity","feature","volcano")) "ggrastr",
          if(family %in% c("identity","feature","markers") && !is.null(o$layer)) c("SeuratObject","Matrix"))
  full <- sort(unique(c(pk,unlist(tools::package_dependencies(pk,db=installed.packages(),recursive=TRUE),use.names=FALSE))),method="radix")
  versions <- setNames(vapply(full,function(x) as.character(packageVersion(x)),character(1)),full)
  list(R=as.character(getRversion()),platform=R.version$platform,packages=as.list(versions))
}
# Keep one exact dependency lock per output. Reopen must not silently use newer packages.
lck <- lock()
fontfile <- systemfonts::match_fonts("Arial")$path
check(grepl("arial",basename(fontfile),ignore.case=TRUE),"Arial is required")
if(reopen) {
  manifest <- jsonlite::read_json(target("native-manifest.json"),simplifyVector=FALSE)
  check(manifest$source_sha256==sha(table_path) && manifest$job_sha256==sha(jobpath),"Input fingerprint mismatch")
  for(n in names(manifest$files)) check(manifest$files[[n]]==sha(target(n)),paste("Changed artifact:",n))
  check(identical(lck,jsonlite::read_json(target("versions.lock.json"),simplifyVector=FALSE)),"R dependency lock mismatch")
  H <- manifest$height_mm
} else {
  d <- read_table(table_path)
  if(family=="cluster") {
    metrics_device <- tempfile(fileext=".pdf")
    grDevices::cairo_pdf(metrics_device,width=W/25.4,height=H/25.4,family="Arial")
  }
  bundle <- switch(family,column=draw_column(),paired=draw_paired(),grouped=draw_grouped(),
                   trajectory=draw_longitudinal(),dose=draw_longitudinal(),identity=draw_embedding(),
                   feature=draw_embedding(),markers=draw_markers(),composition=draw_composition(),
                   volcano=draw_volcano(),cluster=make_heat(),survival=draw_survival(),
                   forest=draw_forest(),roc=draw_roc())
  if(family=="cluster") {
    invisible(grDevices::dev.off())
    unlink(metrics_device)
  }
  if(nzchar(job$source %||% "")) bundle$info$caption <- paste(bundle$info$caption,job$source,sep="\n")
  attr(bundle$plot,"bfw") <- bundle$info
  saveRDS(bundle$plot,target("figure.rds"),compress="gzip")
  rm(bundle,d)
  write_json(lck,target("versions.lock.json"))
}
p <- readRDS(target("figure.rds"))
info <- attr(p,"bfw")
check(!is.null(info),"Missing native object metadata")
# ggplot_build/ComplexHeatmap::draw may open a default output device without a sink.
check_device <- tempfile(fileext=".pdf")
grDevices::cairo_pdf(check_device,width=W/25.4,height=H/25.4,family="Arial")
snap <- extract_layers(p,info)
invisible(grDevices::dev.off())
unlink(check_device)
summary <- c(list(family=family,view=view,reopened=TRUE,width_mm=W,height_mm=H,dpi=dpi,
                  source_sha256=sha(table_path),job_sha256=sha(jobpath)),info,snap$read)
if(reopen) {
  tmp <- tempfile(fileext=".json")
  write_json(snap$layers,tmp)
  check(sha(tmp)==sha(target("layers.json")),"Restored plot layers changed")
  write_json(summary,tmp)
  check(sha(tmp)==sha(target("readback.json")),"Restored readback changed")
  unlink(tmp)
  cat("Reopened and verified",paste(family,view,sep="."),"\n")
} else {
  write_json(snap$layers,target("layers.json"))
  write_json(summary,target("readback.json"))
  writeLines(enc2utf8(info$caption),target("caption.txt"),useBytes=TRUE)
  for(ext in c("png","pdf","svg")) device(ext,p,info)
  writeLines(capture.output(sessionInfo()),target("sessionInfo.txt"))
  names_out <- c("figure.png","figure.svg","figure.pdf","figure.rds","layers.json",
                 "readback.json","versions.lock.json","caption.txt","sessionInfo.txt")
  if(!is.null(info$assay_slot)) names_out <- c(names_out,"seurat.rds")
  fingerprints <- setNames(vapply(names_out,function(x) sha(target(x)),character(1)),names_out)
  manifest <- list(source_sha256=sha(table_path),job_sha256=sha(jobpath),width_mm=W,height_mm=H,
                  files=as.list(fingerprints),font=basename(fontfile),renderer="R")
  write_json(manifest,target("native-manifest.json"))
  cat("Rendered and read back",paste(family,view,sep="."),"\n")
}
