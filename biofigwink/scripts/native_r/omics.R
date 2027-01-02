# The supplied expression scale is retained. Transformations are never inferred
# from a feature name, a plot title, or whether a matrix contains integers.
cells <- function() {
  z <- data.frame(id=ids(),group=select_groups(optional=family=="feature"))
  set_groups(z$group)
  z
}
expr_values <- function(z,features,xy=FALSE) {
  check(length(features)>0 && !anyDuplicated(features),"Provide distinct measured feature names")
  x <- vapply(features,function(f) num(field(f),f,TRUE),numeric(nrow(z)))
  rownames(x) <- z$id
  check(all(is.na(x) | x>=0),"Expression must be nonnegative on the supplied scale")
  check(!anyNA(x) || isTRUE(o$allow_missing),"Expression contains missing values. Specify a measured-cell policy.")
  if((o$layer %||% "") %in% c("umi","counts","raw")) check(all(is.na(x) | abs(x-round(x))<1e-9),"Raw UMI counts must be integers")
  # Preserve the original count or transformed data slot. Never substitute zero
  # for an unmeasured entry. Reopen the Seurat object and align by barcode.
  if(!is.null(o$layer) && o$layer %in% c("umi","raw","counts","ln1p_cp10k") && !anyNA(x) &&
     !any(grepl("[_|]",features))) {
    slot <- if(o$layer=="ln1p_cp10k") "data" else "counts"
    mat <- Matrix::Matrix(t(x),sparse=TRUE)
    assay <- if(slot=="counts") SeuratObject::CreateAssayObject(counts=mat) else SeuratObject::CreateAssayObject(data=mat)
    obj <- SeuratObject::CreateSeuratObject(counts=assay,project="BioFigWink")
    SeuratObject::Idents(obj) <- factor(z$group,levels=groups)
    if(xy) {
      coord <- cbind(UMAP_1=z$x,UMAP_2=z$y)
      rownames(coord) <- z$id
      obj[["umap"]] <- SeuratObject::CreateDimReducObject(embeddings=coord,key="UMAP_",assay="RNA")
    }
    saveRDS(obj,target("seurat.rds"))
    obj <- readRDS(target("seurat.rds"))
    check(identical(colnames(obj),z$id),"Restored Seurat cell order mismatch")
    equal(SeuratObject::Idents(obj),z$group,"Seurat group")
    if(xy) {
      coord <- SeuratObject::Embeddings(obj,"umap")[z$id,,drop=FALSE]
      equal(coord[,1],z$x,"Seurat embedding x")
      equal(coord[,2],z$y,"Seurat embedding y")
    }
    restored <- t(as.matrix(SeuratObject::LayerData(obj,assay="RNA",layer=slot)[features,z$id,drop=FALSE]))
    equal(restored,x,"Seurat expression")
    x <- restored
    seurat_slot <<- slot
  }
  x
}
dense_layer <- function(layer,n) {
  if(n>=20000) ggrastr::rasterise(layer,dpi=dpi,dev="ragg") else layer
}
draw_embedding <- function() {
  z <- cells()
  z$x <- num(field(o$x),o$x)
  z$y <- num(field(o$y),o$y)
  check(diff(range(z$x))>0 && diff(range(z$y))>0,"Degenerate embedding")
  feature <- family=="feature"
  feats <- char(o$features %||% o$feature)
  if(feature || (length(feats)>0 && !is.null(o$layer))) {
    values <- expr_values(z,if(feature)feats[1] else feats,TRUE)
    if(feature) z$value <- values[,1]
  }
  if(!is.null(o$split)) {
    split <- key(field(o$split),o$split)
    z$panel <- factor(split,levels=ordered_keys(split,o$split_order))
  }
  # Physical arrow lengths are tied to ranges, with space reserved below and
  # left of the measured embedding. Coordinates themselves are never rescaled.
  span <- max(diff(range(z$x)),diff(range(z$y)))
  origin <- c(min(z$x)-.02*span,min(z$y)-.02*span)
  axis_units <- .16*span
  pointsize <- max(.18,min(.94,40/sqrt(nrow(z))))*sqrt(W/120)
  if(feature) {
    z <- z[order(z$value,z$id,method="radix",na.last=FALSE),]
    check(any(is.finite(z$value)),"Feature was not measured")
    top <- o$saturation %||% max(z$value,na.rm=TRUE)
    if(top==0) top <- 1
    check(is.finite(top) && top>0,"Invalid expression scale limit")
    saturated <- sum(z$value>top,na.rm=TRUE)
    expr <- o$expression_label %||% o$ylabel %||% "Expression"
    lab <- if(saturated) paste0(expr,"\nCap at ",format(top)) else expr
    dots <- geom_point(data=z,aes(x=x,y=y,colour=value),shape=16,size=pointsize,stroke=0)
    colour <- scale_colour_gradientn(name=lab,colours=c("#E0E2E7","#C4AADC","#975BC2","#652795","#350461"),
                       limits=c(0,top),oob=scales::squish,na.value="#353535",guide=guide_colourbar(
                       theme=theme(legend.key.height=unit(30,"mm"),legend.key.width=unit(3.3,"mm"))))
    missing <- sum(is.na(z$value))
    cap <- paste0(feats[1],", ",expr,". Values on the supplied scale. ",saturated,
                  " values capped above ",top,". ",missing," unmeasured cells",
                  if(missing)" are dark grey" else "",".")
  } else {
    # Stable barcode order prevents group-sorted overpainting.
    z <- z[order(z$id,method="radix"),]
    dots <- geom_point(data=z,aes(x=x,y=y,colour=group),shape=16,size=pointsize,stroke=0)
    colour <- scale_colour_manual(name=NULL,values=pal,limits=groups,
              guide=guide_legend(ncol=if(length(groups)>12 && W>=145)2 else 1,override.aes=list(size=2.6)))
    cap <- paste0("Supplied cell identities and embedding, ",nrow(z)," cells. ",
                  same_names(groups,as.integer(table(factor(z$group,levels=groups)))),".")
  }
  p <- ggplot()+make_theme()+blank_panel()+
       dense_layer(dots,nrow(z))+colour+coord_fixed()+
       theme(axis.text=element_blank(),legend.position="right",legend.key.width=unit(4,"mm"),
             legend.key.height=unit(4.5,"mm"),legend.key.spacing.y=unit(.7,"mm"),
             legend.box.spacing=unit(3,"mm"),plot.title=element_text(size=fs+1,face="bold",hjust=.5))+
       scale_x_continuous(expand=expansion(mult=c(.09,.02)))+
       scale_y_continuous(expand=expansion(mult=c(.09,.02)))
  p <- p+labs(x=NULL,y=NULL)
  if(feature) p <- p+labs(title=feats[1])
  if(!is.null(o$split)) p <- p+facet_wrap(vars(panel),ncol=panel_grid(levels(z$panel),1,24,26,24))
  arrows <- data.frame(x=origin[1],y=origin[2],xend=origin[1]+c(axis_units,0),yend=origin[2]+c(0,axis_units))
  labels <- data.frame(x=origin[1]+c(.5*axis_units,-.044*span),y=origin[2]+c(-.044*span,.5*axis_units),
                       label=c(o$axis_x %||% "UMAP 1",o$axis_y %||% "UMAP 2"),angle=c(0,90))
  if(!is.null(o$split)) {
    arrows$panel <- labels$panel <- factor(levels(z$panel)[1],levels=levels(z$panel))
  }
  p <- p+geom_segment(data=arrows,aes(x=x,y=y,xend=xend,yend=yend),linewidth=axisw,
                      arrow=grid::arrow(type="closed",length=unit(1.1,"mm")))+
       geom_text(data=labels,aes(x=x,y=y,label=label,angle=angle),family="Arial",size=fs/2.845)
  res(p,cap,list(points=1,axes=2,labels=3),layer=o$layer,assay_slot=seurat_slot,
      feature=if(feature)feats[1] else NULL,saturation=if(feature)top else NULL,
      rasterized=if(nrow(z)>=20000)"observations only" else "none")
}
draw_markers <- function() {
  z <- cells()
  feats <- char(o$features)
  x <- expr_values(z,feats)
  s <- do.call(rbind,lapply(groups,function(g) {
    a <- x[z$group==g,,drop=FALSE]
    measured <- colSums(is.finite(a))
    data.frame(group=g,feature=feats,n=measured,mean=colMeans(a,na.rm=TRUE),fraction=colMeans(a>0,na.rm=TRUE))
  }))
  s$i <- match(s$feature,feats)
  s$j <- length(groups)+1-match(s$group,groups)
  check(any(s$n>0),"No measured cells")
  expr <- o$expression_label %||% o$ylabel %||% "expression"
  s$visible <- ifelse(s$n>0 & s$fraction>0,1,0)
  s$area <- ifelse(s$n>0,s$fraction,0)
  if(is.null(job$height_mm)) H <<- max(64,6*length(groups)+25)
  legend_bottom <- W<117 || (W-max(size_text(groups))-38)<4.5*length(feats)
  if(legend_bottom && is.null(job$height_mm)) H <<- H+19
  dot_max <- max(2,min(6.2,(W-max(size_text(groups))-if(legend_bottom)12 else 44)/length(feats),
                         (H-if(legend_bottom)43 else 24)/length(groups)))
  maxval <- max(s$mean,na.rm=TRUE)
  p <- ggplot()+make_theme()+blank_panel()+
    geom_point(data=s,aes(x=i,y=j,colour=mean,size=area,alpha=visible),shape=16,stroke=0)+
    scale_alpha_identity()+
    scale_x_continuous(breaks=seq_along(feats),labels=feats,expand=expansion(add=.65))+
    scale_y_continuous(breaks=seq_along(groups),labels=rev(groups),expand=expansion(add=.65))+
    scale_size_area(name="Cells expressing (%)",max_size=dot_max,limits=c(0,1),breaks=c(.25,.5,1),
                    labels=c("25","50","100"),guide=guide_legend(order=1,override.aes=list(colour="#454A50",alpha=1)))+
    scale_colour_gradientn(name=paste("Mean",expr),limits=c(0,max(maxval,.001)),
      colours=c("#CFCDE8","#9F9AD0","#8161B1","#5F338A","#361158"),
      guide=guide_colourbar(order=2,theme=theme(legend.key.width=unit(if(legend_bottom)26 else 3.3,"mm"),
                                                legend.key.height=unit(if(legend_bottom)3.3 else 25,"mm"))))+
    theme(axis.text.x=element_text(angle=50,hjust=1,vjust=1),legend.position=if(legend_bottom)"bottom" else "right",
          legend.box.spacing=unit(3,"mm"),legend.key.height=unit(6,"mm"),legend.spacing.y=unit(3,"mm"),
          legend.title.position="top",legend.box.just="left",legend.location=if(legend_bottom)"plot" else "panel",
          legend.spacing.x=unit(if(legend_bottom)4 else 2,"mm"),legend.key.spacing.x=unit(if(legend_bottom)1 else 2,"mm"))
  p <- p+labs(x=NULL,y=NULL)
  if(any(s$n==0)) p <- p+geom_point(data=s[s$n==0,],aes(x=i,y=j),shape=4,size=1.8,stroke=.4,colour="#444444")
  cap <- paste0("Area is proportional to the percentage of measured cells with expression > 0. Colour shows the arithmetic mean of ",
                expr," including zeros. ",if(any(s$n==0))"Crosses denote unmeasured combinations. " else "",
                "Cell counts by identity. ",same_names(groups,as.integer(table(factor(z$group,levels=groups)))),".")
  res(p,cap,list(points=1),features=I(feats),layer=o$layer,assay_slot=seurat_slot,max_size=dot_max)
}
draw_composition <- function() {
  z <- cells()
  z$donor <- if(is.null(o$donor))"All" else key(field(o$donor),o$donor)
  donors <- ordered_keys(z$donor,o$donor_order)
  counts <- table(factor(z$group,levels=groups),factor(z$donor,levels=donors))
  s <- expand.grid(group=groups,donor=donors,stringsAsFactors=FALSE)
  s$n <- as.integer(counts)
  s$total <- as.integer(colSums(counts)[match(s$donor,donors)])
  s$y <- if(view=="share")100*s$n/s$total else s$n
  label <- if(view=="share")"Cells (%)" else "Cell count"
  if(length(donors)==1) {
    s$x <- match(s$group,groups)
    angle <- angle_x(groups)
    if(is.null(job$height_mm) && angle>0) H <<- max(H,.48*W+max(size_text(groups))*sinpi(angle/180)+14)
    p <- ggplot()+make_theme()+
      geom_col(data=s,aes(x=x,y=y,fill=group),width=.69,position="identity")+
      group_fill(FALSE)+scale_x_continuous(breaks=seq_along(groups),labels=groups,expand=expansion(add=.66))+
      scale_y_continuous(expand=expansion(mult=c(0,.07)))+labs(x=NULL,y=label)+axis_x(groups,angle)
  } else {
    s$x <- match(s$donor,donors)
    s$stratum <- factor(s$group,levels=groups)
    p <- ggplot()+make_theme()+
      geom_col(data=s,aes(x=x,y=y,fill=stratum,group=stratum),width=.78,position="stack")+
      scale_fill_manual(name=NULL,values=pal,limits=groups,guide=leg())+
      scale_x_continuous(breaks=seq_along(donors),labels=donors,expand=expansion(add=.66))+
      scale_y_continuous(expand=expansion(mult=c(0,.045)))+labs(x=o$donor,y=label)+axis_x(donors)
  }
  cap <- paste0(if(view=="share")"Cell percentages among captured cells" else "Captured cell counts",
                if(is.null(o$donor))" pooled over the supplied table. " else " within each donor. ",
                "Totals. ",same_names(donors,colSums(counts)),".")
  res(p,cap,list(bars=1),donors=I(donors))
}
draw_volcano <- function() {
  z <- data.frame(id=ids(default="id"),x=num(field(o$x %||% o$effect_column %||% "log2FoldChange"),"log2FC",TRUE),
                  q=num(field(o$padj %||% o$y %||% "padj"),"adjusted P",TRUE))
  z <- z[complete.cases(z),]
  check(nrow(z)>0 && all(z$q>0 & z$q<=1),"Provide positive adjusted P values through 1. Zero requires a documented reporting limit.")
  cut <- o$alpha %||% .05
  effect <- o$effect %||% 1
  check(cut>0 && cut<1 && effect>0,"Invalid volcano thresholds")
  use_q <- isTRUE(o$alpha_inclusive)
  use_fc <- !identical(o$effect_inclusive,FALSE)
  z$y <- -log10(z$q)
  pass <- (if(use_q)z$q<=cut else z$q<cut) & (if(use_fc)abs(z$x)>=effect else abs(z$x)>effect)
  z$state <- ifelse(pass,ifelse(z$x>0,"up","down"),"other")
  z <- z[order(pass,z$y,z$id,method="radix"),]
  states <- c(down=colours[1],up=colours[2],other="#C4C8CE")
  text <- o$xlabel %||% "log₂ fold change"
  if(!is.null(o$contrast)) text <- paste0(text," (",o$contrast,")")
  pts <- geom_point(data=z,aes(x=x,y=y,colour=state),stroke=0,shape=16,size=max(.4,min(1.05,108/sqrt(nrow(z)))))
  p <- ggplot()+make_theme()+
    dense_layer(pts,nrow(z))+scale_colour_manual(name=NULL,values=states,limits=names(states),
      labels=c("Down","Up","Other"),guide=guide_legend(override.aes=list(size=2.3)))+
    geom_vline(xintercept=c(-effect,effect),colour="#62646B",linewidth=axisw*.83,linetype="dashed")+
    geom_hline(yintercept=-log10(cut),colour="#62646B",linewidth=axisw*.83,linetype="dashed")+
    scale_y_continuous(expand=expansion(mult=c(.018,.055)))+labs(x=text,y="−log₁₀ adjusted P")
  cap <- paste0(if(!is.null(o$contrast)) paste0(o$contrast,". ") else "",
                "Adjusted P ",if(use_q)"≤ " else "< ",cut," and absolute log₂ fold change ",if(use_fc)"≥ " else "> ",effect,
                ". ",sum(z$state=="up")," up, ",sum(z$state=="down")," down. ",nrow(d)-nrow(z)," missing rows excluded.")
  res(p,cap,list(points=1,effect_lines=2,p_line=3),state_colours=as.list(states),
      alpha=cut,effect=effect,alpha_inclusive=use_q,effect_inclusive=use_fc,excluded=nrow(d)-nrow(z),
      rasterized=if(nrow(z)>=20000)"observations only" else "none")
}
read_omics <- function(info,data,layer,check_group) {
  if(family=="composition") {
    z <- data("bars")
    a <- layer("bars")
    check_group(a,z,"fill")
    equal(a$x,z$x,"category")
    return(data.frame(group=z$group,n=z$n,total=z$total,y=a$ymax-a$ymin,donor=z$donor))
  }
  z <- data("points")
  a <- layer("points")
  if(family=="markers") {
    equal((a$size/info$max_size)^2,z$area,"detection area")
    check(all(a$alpha[z$area==0]==0),"Zero expression produced visible dots")
    return(data.frame(group=rev(info$groups)[round(a$y)],feature=info$features[round(a$x)],n=z$n,
                      mean=z$mean,fraction=ifelse(z$n>0,(a$size/info$max_size)^2,NA_real_),size=a$size,colour=a$colour))
  }
  if(family=="volcano") {
    state <- names(info$state_colours)[match(a$colour,unlist(info$state_colours))]
    equal(state,z$state,"volcano direction")
    equal(sort(layer("effect_lines")$xintercept),c(-info$effect,info$effect),"fold-change lines")
    equal(layer("p_line")$yintercept,-log10(info$alpha),"adjusted P line")
    return(data.frame(id=z$id,x=a$x,y=a$y,state=state))
  }
  equal(a$x,z$x,"embedding x")
  equal(a$y,z$y,"embedding y")
  records <- data.frame(id=z$id,group=z$group,x=a$x,y=a$y)
  if(family=="identity") check_group(a,z) else records$value <- z$value
  if("panel" %in% names(z)) records$panel <- z$panel
  records$colour <- a$colour
  records
}
