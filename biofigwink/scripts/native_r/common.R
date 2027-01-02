# Shared validation, device-independent dimensions and legend rules.
'%||%' <- function(x,y) if(is.null(x) || !length(x) || (length(x)==1 && !is.list(x) && identical(x,""))) y else x
check <- function(ok,msg) if(!isTRUE(ok)) stop(msg,call.=FALSE)
char <- function(x) as.character(unlist(x,use.names=FALSE))
num <- function(x,name,missing=FALSE) {
  v <- suppressWarnings(as.numeric(x))
  check(all(is.finite(v) | (missing & is.na(x))),paste("Invalid or missing number:",name))
  v
}
field <- function(name) {
  check(length(name)==1 && name %in% names(d),paste("Missing data column:",name))
  d[[name]]
}
key <- function(x,name) {
  check(!anyNA(x) && all(nzchar(trimws(x))),paste("Empty key:",name))
  as.character(x)
}
ids <- function(required=TRUE,default=NULL,unique=TRUE) {
  nm <- o$id %||% default
  if(is.null(nm)) {
    check(!required,"Supply an observation ID")
    return(as.character(seq_len(nrow(d))))
  }
  z <- key(field(nm),nm)
  if(unique) check(!anyDuplicated(z),"Duplicate observation ID")
  z
}
ordered_keys <- function(x,declared=NULL) {
  z <- if(is.null(declared)) sort(unique(x),method="radix") else char(declared)
  check(setequal(x,z) && !anyDuplicated(z),"Declared order does not match observed groups")
  z
}
select_groups <- function(optional=FALSE,default=NULL) {
  nm <- o$group %||% default
  if(is.null(nm)) {
    check(optional,"Supply a grouping column")
    return(rep("All",nrow(d)))
  }
  key(field(nm),nm)
}
set_groups <- function(x,declared=o$order) {
  g <- ordered_keys(x,declared)
  groups <<- g
  if(length(g)>length(colours)) colours <<- c(colours,grDevices::hcl.colors(length(g)-length(colours), "Dark 3"))
  pal <<- setNames(colours[seq_along(g)],g)
  check(!anyDuplicated(toupper(pal)),"Duplicate group colours")
  invisible(g)
}
resolve_path <- function(name) {
  normalized <- if(grepl("^([[:alpha:]]:|/|\\\\)",name)) name else file.path(dirname(jobpath),name)
  normalizePath(normalized,winslash="/",mustWork=TRUE)
}
read_table <- function(file) {
  z <- read.csv(file,header=TRUE,check.names=FALSE,stringsAsFactors=FALSE,
                colClasses="character",na.strings=c("","NA","NaN"),fileEncoding="UTF-8-BOM",fill=FALSE,
                sep=if(grepl("\\.tsv$",file,ignore.case=TRUE)) "\t" else ",",row.names=NULL)
  check(!anyDuplicated(names(z)) && nrow(z)>0 && all(nzchar(names(z))),"Invalid table or duplicate headers")
  z
}
equal <- function(a,b,what) {
  ok <- if(is.numeric(a) && is.numeric(b))
          isTRUE(all.equal(as.numeric(a),as.numeric(b),tolerance=1e-10,check.attributes=FALSE))
        else identical(as.character(a),as.character(b))
  check(ok,paste("Layer mismatch:",what))
}
size_text <- function(x) systemfonts::string_width(as.character(x),family="Arial",size=fs,res=720)/720*25.4
angle_x <- function(x,space=W-21) {
  spacing <- space / length(x)
  if(max(size_text(x))<spacing-1) return(0)
  for(angle in c(30,45,60)) if((fs*25.4/72+0.6)/sinpi(angle/180)<=spacing) return(angle)
  60
}
axis_x <- function(x,angle=angle_x(x)) theme(axis.text.x=element_text(angle=angle,hjust=if(angle)1 else .5,vjust=if(angle)1 else .5))
make_theme <- function() {
  theme_classic(base_size=fs,base_family="Arial",base_line_size=axisw) +
    theme(text=element_text(colour="black"),axis.line=element_line(linewidth=axisw,colour="black"),
          axis.ticks=element_line(linewidth=axisw,colour="black"),axis.ticks.length=unit(1.1,"mm"),
          axis.text=element_text(colour="black",size=fs),axis.title=element_text(size=fs+.6),
          axis.title.x=element_text(margin=margin(t=4)),axis.title.y=element_text(margin=margin(r=4)),
          legend.position="top",legend.margin=margin(0,0,0,0),legend.box.spacing=unit(2,"mm"),
          legend.spacing.x=unit(2,"mm"),legend.key.width=unit(6,"mm"),legend.key.height=unit(4,"mm"),
          legend.text=element_text(size=fs),legend.title=element_text(size=fs),legend.background=element_blank(),
          legend.key=element_blank(),legend.key.spacing.x=unit(2,"mm"),
          panel.spacing=unit(3,"mm"),strip.background=element_blank(),
          strip.text=element_text(size=fs+.5,face="bold",margin=margin(b=4)),
          plot.margin=margin(3.0,4.0,3.0,3.0,unit="mm"),plot.background=element_rect(fill="white",colour=NA))
}
blank_panel <- function() theme(axis.line=element_blank(),axis.ticks=element_blank(),axis.title.x=element_blank(),axis.title.y=element_blank())
leg <- function(names=groups) guide_legend(ncol=max(1,min(length(names),floor((W-16)/(max(size_text(names))+11)))),byrow=TRUE)
group_colour <- function(show=TRUE) scale_colour_manual(name=NULL,values=pal,limits=groups,guide=if(show && length(groups)>1) leg() else "none")
group_fill <- function(show=TRUE) scale_fill_manual(name=NULL,values=pal,limits=groups,guide=if(show && length(groups)>1) leg() else "none")
group_shape <- function() scale_shape_manual(name=NULL,values=setNames(rep(c(16,17,15,18,3,4,8),length.out=length(groups)),groups),limits=groups,
                                            guide=if(length(groups)>1)leg() else "none")
same_names <- function(g,n) paste(paste0(g,", n = ",n),collapse=". ")
line_ref <- function() geom_hline(yintercept=0,linewidth=axisw,colour="#74787E")
res <- function(plot,caption,roles,...) {
  list(plot=plot,info=c(list(caption=caption,roles=roles,groups=I(groups),palette=as.list(pal)),list(...)))
}
write_json <- function(x,path) jsonlite::write_json(x,path,auto_unbox=TRUE,na="null",null="null",digits=NA,pretty=FALSE)
sha <- function(path) digest::digest(file=path,algo="sha256",serialize=FALSE)
bounded <- function(x,default,lo,hi) {
  if(!is.numeric(x) || length(x)!=1 || !is.finite(x)) return(default)
  max(lo,min(hi,x))
}
init_spec <- function() {
  w <- job$width_mm %||% 120
  check(is.numeric(w) && w>=45 && w<=600,"Invalid width in mm")
  W <<- w
  h <- job$height_mm %||% max(56,w*switch(family,roc=.96,cluster=.84,identity=.77,feature=.77,
                            markers=.64,forest=.40,composition=.67,survival=if(view=="risk").81 else .65,.67))
  check(is.numeric(h) && h>=32 && h<=600,"Invalid height in mm")
  H <<- h
  dpi <<- job$dpi %||% 600
  check(is.numeric(dpi) && dpi>=72 && dpi<=2400,"Invalid device resolution")
  sty <- job$panel_reference$style
  fs <<- bounded(sty$label_pt,if(w<100)7.5 else 8,6.5,11)
  axisw <<- bounded(sty$axis_pt,.65,.45,1.0)/2.845
  lw <<- bounded(sty$line_pt,.95,.5,1.65)/2.845
  dot <<- bounded(sty$point_pt,4.7,3.4,6.0)/2.13
  base <- c("#365F98","#C25052","#2A8977","#915FAB","#D0892D","#589EBE","#8D505D","#807F33",
            "#CC7098","#6E573F","#4E6C71","#8571CE","#BC692E","#637D48","#9F486B","#846C7B")
  pp <- char(job$palette)
  if(length(pp)) base[seq_along(pp)] <- pp
  check(all(grepl("^#[A-Fa-f0-9]{6}$",base)) && !any(toupper(base) %in% c("#FFFFFF","#0C716E")),"Ineligible colour")
  colours <<- unname(base)
  groups <<- character()
  pal <<- character()
  xl <<- o$xlabel %||% o$x %||% ""
  yl <<- o$ylabel %||% o$y %||% ""
}

# Allocate equal scales from measured strip widths and actual printable area.
panel_grid <- function(labels, aspect, margin, min_width, min_height) {
  n <- length(labels)
  cols <- seq_len(n)
  rows <- ceiling(n/cols)
  pw <- (W-margin-3*(cols-1))/cols
  ph <- (H-12-9*(rows-1))/rows
  fits <- pw >= max(min_width, max(size_text(labels))*1.10+2)
  if (!any(fits)) stop("Reflow to a wider page for facet labels")
  required <- rows*min_height+9*(rows-1)+12
  if (is.null(job$height_mm)) ph <- pmax(ph,min_height)
  fits <- fits & ph >= min_height & required <= 600
  if (!any(fits)) stop("Reflow to a wider or taller page for facets")
  empty <- (cols*rows-n)/(cols*rows)
  cost <- abs(log(pmax(pw,1)/pmax(ph,1)/aspect))+2*empty
  if(is.null(job$height_mm)) cost <- cost+pmax(0,required-H)/H
  k <- which.min(ifelse(fits,cost,Inf))
  if(is.null(job$height_mm)) H <<- max(H,required[k])
  cols[k]
}
