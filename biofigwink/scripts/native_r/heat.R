# Standardize log2(1 + count) by each row's population SD. Rows without
# variation stay in the matrix as undefined rather than being drawn as zero.
# ComplexHeatmap opens pdf(NULL) internally for legend measurement. Register a
# metrically compatible family only on that non-export device. Production
# Cairo, ragg and svglite devices all load the verified Arial font directly.
grDevices::pdfFonts(Arial=grDevices::pdfFonts("sans")$sans)
make_heat <- function() {
  row_ids <- ids(default=names(d)[1])
  samples <- char(o$samples %||% setdiff(names(d),o$id %||% names(d)[1]))
  check(length(samples)>=2 && !anyDuplicated(samples),"Specify distinct matrix sample columns")
  raw <- vapply(samples,function(s) num(field(s),s,TRUE),numeric(nrow(d)))
  check(all(raw>=0|is.na(raw)),"Nonnegative abundance required before log transform")
  rownames(raw) <- row_ids
  M <- log2(1+raw)
  centred <- M-rowMeans(M,na.rm=TRUE)
  scale <- sqrt(rowMeans(centred^2,na.rm=TRUE))
  valid <- is.finite(scale) & scale>0
  check(all(valid) || isTRUE(o$allow_undefined_rows),"Constant or unmeasured rows require explicit handling")
  check(!anyNA(M) || isTRUE(o$allow_missing),"Matrix contains unmeasured values")
  check(sum(valid)>=2,"At least two variable measured rows are required")
  z <- centred/scale
  z[!valid,] <- NA_real_
  cluster <- function(a) {
    d <- stats::dist(a,method="euclidean")
    check(all(is.finite(d)),"Cannot cluster disjoint measurements")
    hclust(d,method="average")
  }
  valid_rows <- z[valid,,drop=FALSE]
  rt <- cluster(valid_rows)
  ro <- c(which(valid)[rt$order],which(!valid))
  ct <- if(view=="columns") cluster(t(valid_rows)) else FALSE
  gp <- function(size=fs) grid::gpar(fontfamily="Arial",fontsize=size,col="black")
  annotation <- NULL
  categories <- NULL
  if(!is.null(o$annotation)) {
    a <- o$annotation
    if(is.data.frame(a)) {
      id_key <- o$annotation_id %||% "sample"
      group_key <- o$annotation_group %||% "group"
      check(all(c(id_key,group_key) %in% names(a)) && !anyDuplicated(a[[id_key]]),"Ambiguous sample annotation keys")
      values <- setNames(key(a[[group_key]],group_key),key(a[[id_key]],id_key))
    } else values <- unlist(a,use.names=TRUE)
    check(!is.null(names(values)) && !anyDuplicated(names(values)) && setequal(samples,names(values)),
          "Annotation must map each matrix sample exactly once")
    categories <- setNames(key(values[samples],"annotation"),samples)
    set_groups(categories)
    annotation <- ComplexHeatmap::HeatmapAnnotation(Group=categories,col=list(Group=pal),show_annotation_name=FALSE,
                       simple_anno_size=unit(2.8,"mm"),annotation_legend_param=list(Group=list(
                       title=o$annotation_title %||% "Group",title_gp=gp(),labels_gp=gp())))
  }
  limit <- max(abs(z),na.rm=TRUE)
  map <- circlize::colorRamp2(c(-limit,0,limit),c("#335C9D","#F8F7F4","#B73246"))
  if(is.null(job$height_mm)) H <<- max(H,min(260,4*nrow(z)+35))
  check(H>=nrow(z)*(fs/72*25.4+.25)+23,"Increase heatmap height or filter rows before plotting")
  cw <- W-max(size_text(row_ids))-22
  angle <- if(cw/ncol(z)>max(size_text(samples))+1) 0 else if(cw/ncol(z)>=5.8) 50 else 90
  check(cw/ncol(z)>=2.8,"Increase heatmap width for readable sample labels")
  obj <- ComplexHeatmap::Heatmap(z,name="Row z score",col=map,na_col="#93979B",top_annotation=annotation,
                 cluster_rows=if(all(valid))rt else FALSE,
                 row_order=if(all(valid))NULL else ro,row_dend_reorder=FALSE,
                 cluster_columns=ct,column_dend_reorder=FALSE,use_raster=FALSE,
                 row_names_gp=gp(),column_names_gp=gp(),column_names_rot=angle,
                 row_dend_width=unit(8,"mm"),column_dend_height=unit(10,"mm"),
                 row_dend_gp=grid::gpar(lwd=.68,col="black"),column_dend_gp=grid::gpar(lwd=.68,col="black"),
                 heatmap_legend_param=list(title_gp=gp(),labels_gp=gp(),direction="horizontal",title_position="leftcenter",legend_width=unit(35,"mm"),
                   grid_height=unit(3.2,"mm"),at=c(-floor(limit*10)/10,0,floor(limit*10)/10)))
  cap <- paste0("Row z scores of log₂(1 + abundance), using population SD. Euclidean distance and average linkage for ",
                if(view=="columns")"rows and columns." else "rows. Original sample order retained.",
                if(anyNA(z))" Grey denotes missing or undefined values." else "",
                if(!all(valid))" Nonvariable or unmeasured rows are retained last and excluded from clustering." else "")
  res(obj,cap,list(matrix=1),annotation=as.list(categories),undefined_rows=I(row_ids[!valid]),
      method="average",distance="euclidean",transformation="log2(1+x), row z score, ddof=0")
}
draw_heat <- function(p) ComplexHeatmap::draw(p,heatmap_legend_side="bottom",annotation_legend_side="bottom",padding=unit(c(3,3,3,6),"mm"))
read_heat <- function(p,info) {
  plot <- draw_heat(p)
  r <- as.integer(ComplexHeatmap::row_order(plot))
  c <- as.integer(ComplexHeatmap::column_order(plot))
  heat <- plot@ht_list[[1]]
  z <- heat@matrix[r,c,drop=FALSE]
  check(setequal(r,seq_len(nrow(z))) && setequal(c,seq_len(ncol(z))),"Duplicated or missing heatmap leaves")
  if(view=="rows") equal(c,seq_len(ncol(z)),"source sample order")
  if(length(info$annotation)) {
    ann <- heat@top_annotation@anno_list$Group@fun@var_env$value
    equal(ann[c],unlist(info$annotation)[colnames(z)],"sample annotations")
  }
  keys <- expand.grid(row=seq_len(nrow(z)),column=seq_len(ncol(z)))
  records <- data.frame(id=rownames(z)[keys$row],sample=colnames(z)[keys$column],y=as.numeric(z),
                        row=keys$row,column=keys$column)
  if(length(info$annotation)) records$group <- unname(unlist(info$annotation)[records$sample])
  list(layers=list(matrix=records,row_order=I(r),column_order=I(c)),
       read=list(records=records,row_order=I(rownames(z)),column_order=I(colnames(z))))
}
