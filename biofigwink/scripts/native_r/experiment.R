# Estimates use observed independent units. Missing scheduled visits split paths.
mean_sd <- function(y) {
  m <- mean(y)
  a <- if(length(y)>1) sd(y) else NA_real_
  data.frame(n=length(y),y=m,low=m-a,high=m+a)
}
summary_rows <- function(z,by,calc=mean_sd) {
  u <- unique(z[by])
  do.call(rbind,lapply(seq_len(nrow(u)),function(i) {
    keep <- Reduce('&',lapply(by,function(b) z[[b]]==u[[b]][i]))
    cbind(u[i,,drop=FALSE], calc(z$y[keep]))
  }))
}
# Place points in estimated physical panel space, preserve all y values exactly.
# Reserve room around the central stem, caps and crossbar before closest-fit packing.
pack_column <- function(y,id,s,step,scale,diam,halfbar,cap) {
  pos <- rep(NA_real_,length(y))
  gap <- diam+.25
  for(i in order(y,id,method="radix")) {
    dy <- (y[i]-y)*scale
    touched <- which(is.finite(pos) & abs(dy)<gap)
    minx <- if(y[i] < s$low || y[i] > s$high) 0 else diam/2+.35
    for(part in list(c(s$low,cap),c(s$y,halfbar),c(s$high,cap))) {
      h <- abs(y[i]-part[1])*scale
      if(h<diam/2+.42) minx <- max(minx,part[2]+sqrt((diam/2+.42)^2-h^2))
    }
    candidates <- c(-minx,minx)
    if(length(touched)) {
      dx <- sqrt(pmax(0,gap^2-dy[touched]^2))
      candidates <- c(candidates,pos[touched]-dx,pos[touched]+dx)
      candidates <- candidates[abs(candidates)>=minx-1e-7]
      for(k in seq_along(touched))
        candidates <- candidates[abs(candidates-pos[touched[k]])>=dx[k]-1e-7]
    }
    balance <- sum(sign(pos),na.rm=TRUE)
    pos[i] <- candidates[order(round(abs(candidates),6),abs(balance+sign(candidates)),seq_along(candidates))][1]
  }
  pos/step
}
draw_column <- function() {
  z <- data.frame(id=ids(FALSE),group=select_groups(),y=num(field(o$y),o$y))
  set_groups(z$group)
  check(length(groups)>1 && min(table(z$group))>=2,"At least two independent units per group are required")
  z <- z[order(match(z$group,groups),z$y,z$id,method="radix"),]
  s <- summary_rows(z,"group",if(view=="mean_sd") mean_sd else function(y)
    data.frame(n=length(y),y=median(y),low=min(y),high=max(y)))
  s$x <- match(s$group,groups)
  step <- (W-23)/length(groups)
  scale <- max(H-26,H*.47)/(1.15*diff(range(z$y,s$low,s$high))+1e-12)
  halfbar <- min(3.5,.135*step)
  cap <- min(1.65,.072*step)
  z$x <- match(z$group,groups)
  for(diam in seq(.75*dot,.79,length.out=9)) {
    offset <- numeric(nrow(z))
    for(i in seq_along(groups)) {
      ix <- z$group==groups[i]
      offset[ix] <- pack_column(z$y[ix],z$id[ix],s[i,],step,scale,diam,halfbar,cap)
    }
    if(max(abs(offset))+diam/step/2<.46) break
  }
  check(max(abs(offset))+diam/step/2<.49,"Too many coincident values for this width. Increase width or facet.")
  z$x <- z$x+offset
  p <- ggplot()+make_theme()+
    geom_errorbar(data=s,aes(x=x,ymin=low,ymax=high),width=2*cap/step,linewidth=lw*.82)+
    geom_segment(data=s,aes(x=x-halfbar/step,xend=x+halfbar/step,y=y,yend=y),linewidth=lw*1.12)+
    geom_point(data=z,aes(x=x,y=y,colour=group),shape=16,stroke=0,size=diam/.75)+
    group_colour(FALSE)+scale_x_continuous(breaks=s$x,labels=s$group,limits=c(.5,length(groups)+.5),expand=c(0,0))+
    scale_y_continuous(expand=expansion(mult=c(.08,.09)))+labs(x=o$xlabel %||% NULL,y=yl)+axis_x(groups)
  captext <- if(view=="mean_sd") "Means and sample SD" else "Medians and minimum to maximum ranges"
  res(p,paste0(captext,". Each point represents one independent unit. ",same_names(s$group,s$n),"."),
      list(interval=1,centre=2,points=3))
}
draw_paired <- function() {
  z <- data.frame(id=ids(),x=num(field(o$x),o$x,TRUE),y=num(field(o$y),o$y,TRUE))
  good <- complete.cases(z)
  z <- z[good,]
  check(nrow(z)>0,"No complete pairs")
  z$delta <- z$y-z$x
  z <- z[order(z$delta,z$id,method="radix"),]
  cap <- paste0("Matched by ",o$id,". ",nrow(z)," complete pairs, ",sum(!good)," incomplete pairs excluded. Change = ",yl," − ",xl,".")
  measure <- o$unit %||% "Measurement"
  p <- ggplot()+make_theme()
  if(view=="slope") {
    z$xpos <- 1
    z$xend <- 2
    p <- p+
      geom_segment(data=z,aes(x=xpos,y=x,xend=xend,yend=y),colour="#77818B",alpha=min(.80,20/nrow(z)+.26),linewidth=lw*.73)+
      geom_point(data=z,aes(x=xpos,y=x),shape=16,stroke=0,size=dot*.9,colour=colours[1])+
      geom_point(data=z,aes(x=xend,y=y),shape=16,stroke=0,size=dot*.9,colour=colours[2])+
      scale_x_continuous(breaks=c(1,2),labels=c(xl,yl),limits=c(.76,2.24),expand=c(0,0))+
      labs(x=NULL,y=measure)+axis_x(c(xl,yl))
    return(res(p,cap,list(pairs=1,before=2,after=3)))
  }
  z$rank <- seq_len(nrow(z))
  z$sign <- ifelse(z$delta<0,"decrease","increase")
  p <- p+geom_col(data=z,aes(x=rank,y=delta,fill=sign),width=.82,position="identity")+
    scale_fill_manual(values=c(decrease=colours[1],increase=colours[2]),guide="none")+line_ref()+
    scale_x_continuous(breaks=if(nrow(z)<10)z$rank else scales::breaks_pretty(n=6),expand=expansion(add=.7))+
    labs(x="Pair rank",y=paste0(yl," − ",xl," (",measure,")"))
  res(p,cap,list(bars=1))
}
draw_grouped <- function() {
  x <- key(field(o$x),o$x)
  numeric_x <- all(is.finite(suppressWarnings(as.numeric(x))))
  if(numeric_x) x <- as.numeric(x)
  lv <- if(is.null(o$levels)) sort(unique(x),method="radix") else if(numeric_x) as.numeric(o$levels) else char(o$levels)
  check(all(x %in% lv) && length(lv)>1 && !anyDuplicated(lv),"Invalid factor levels")
  z <- data.frame(id=ids(FALSE,unique=FALSE),x=x,group=select_groups(),y=num(field(o$y),o$y,TRUE))
  check(!anyDuplicated(z[c("x","group","id")]),"Repeated unit within a factor combination")
  set_groups(z$group)
  k <- length(groups)
  check(k>=2,"Supply at least two groups")
  s <- summary_rows(z[!is.na(z$y),],c("group","x"))
  check(!is.null(s) && setequal(groups,s$group),"A group has no measured outcomes")
  s$i <- match(s$x,lv)
  s$g <- match(s$group,groups)
  s <- s[order(s$g,s$i),]
  xscale <- scale_x_continuous(breaks=seq_along(lv),labels=as.character(lv),limits=c(.5,length(lv)+.5),expand=c(0,0))
  p <- ggplot()+make_theme()+labs(x=xl,y=yl)
  if(view=="contrast") {
    check(k==2,"Contrasts require two ordered groups")
    h <- merge(s[s$g==1,],s[s$g==2,],by=c("x","i"),suffixes=c("1","2"))
    check(nrow(h)>0 && (nrow(h)==length(lv) || isTRUE(o$allow_incomplete)),"Contrasts require both groups at each level")
    h$y <- h$y2-h$y1
    p <- p+geom_col(data=h,aes(x=i,y=y),width=.60,position="identity",fill=colours[2])+line_ref()+xscale+axis_x(lv)+
      labs(y=paste0(yl,"\n",groups[2]," − ",groups[1]))
    return(res(p,paste0("Mean difference, ",groups[2]," minus ",groups[1],". Only levels observed in both groups are estimated."),
               list(contrast=1),levels=I(lv)))
  }
  if(view=="bars") {
    check(all(s$n>1),"SD requires two units per observed combination")
    s$position <- s$i+(s$g-(k+1)/2)*.80/k
    p <- p+geom_col(data=s,aes(x=position,y=y,fill=group),width=.735/k,position="identity",
                   colour="black",linewidth=axisw*.84)+
      geom_errorbar(data=s,aes(x=position,ymin=low,ymax=high),linewidth=lw*.8,width=.29/k)+
      group_fill()+xscale+axis_x(lv)
    if(min(s$low)>=0) p <- p+scale_y_continuous(expand=expansion(mult=c(0,.08)))
    return(res(p,"Group means and sample SD. Empty combinations have no bar.",list(bars=1,interval=2),levels=I(lv)))
  }
  use_numeric <- numeric_x && !is.unsorted(lv)
  s$position <- if(use_numeric) s$x else s$i
  s$segment <- cumsum(c(TRUE,diff(s$i)!=1|diff(s$g)!=0))
  lines <- s[ave(s$i,s$segment,FUN=length)>1,]
  p <- p+geom_path(data=lines,aes(x=position,y=y,colour=group,group=segment),linewidth=lw)+
    geom_point(data=s,aes(x=position,y=y,colour=group,shape=group),size=dot,stroke=0)+
    group_colour()+group_shape()
  if(!use_numeric) p <- p+xscale+axis_x(lv)
  res(p,"Points are means. Lines join adjacent observed factor levels within each group.",list(lines=1,points=2),levels=I(lv))
}
draw_longitudinal <- function() {
  mean_view <- view %in% c("mean","response")
  z <- data.frame(id=ids(!mean_view,unique=FALSE),x=num(field(o$x),o$x),group=select_groups(TRUE),y=num(field(o$y),o$y,TRUE))
  check(!anyDuplicated(z[c("id","x")]),"Repeated observations at one visit. Resolve technical replicates first.")
  check(!anyDuplicated(unique(z[c("group","id")])$id),"Subject changes group between visits")
  if(family=="dose") check(all(z$x>=0),"Negative dose in untransformed source")
  set_groups(z$group)
  visits <- if(is.null(o$visits)) sort(unique(c(z$x,as.numeric(o$levels)))) else num(o$visits,"visits")
  check(all(z$x %in% visits) && !is.unsorted(visits,strictly=TRUE),"Visits must increase and cover the data")
  check(length(visits)>=2 && all(is.finite(visits)),"At least two finite scheduled values are required")
  z <- z[is.finite(z$y),]
  check(setequal(z$group,groups),"An entire group is unmeasured")
  missing <- nrow(d)-nrow(z)
  ylabel <- yl
  if(view=="delta") {
    baseline <- o$baseline %||% min(visits)
    b <- z[z$x==baseline,]
    check(all(z$id %in% b$id),"Subject without the specified baseline")
    z$y <- z$y-b$y[match(z$id,b$id)]
    ylabel <- paste("Change in",yl)
  }
  if(mean_view) {
    z <- summary_rows(z,c("group","x"))
    check(all(z$n>=2) || isTRUE(o$allow_singleton),"At least two units per observed visit are required for sample SD")
    series <- match(z$group,groups)
  } else {
    series <- match(z$id,sort(unique(z$id),method="radix"))
    check(anyDuplicated(z$id)>0,"Individual curves require repeated observations")
  }
  ord <- order(series,z$x)
  z <- z[ord,]
  i <- match(z$x,visits)
  z$segment <- cumsum(c(TRUE,diff(i)!=1|diff(series[ord])!=0))
  faceted <- (mean_view && length(groups)>2) || (!mean_view && length(groups)>1 && length(unique(z$id))>12)
  if(faceted) z$group <- factor(z$group,levels=groups)
  lines <- z[ave(z$x,z$segment,FUN=length)>1,]
  p <- ggplot()+make_theme()+labs(x=xl,y=ylabel)
  if(mean_view) {
    z$cap <- pmin(diff(range(visits))*.021,min(diff(visits))*.45)
    p <- p+geom_errorbar(data=z,aes(x=x,ymin=low,ymax=high,colour=group,width=cap),na.rm=TRUE,linewidth=lw*.78,show.legend=FALSE)+
      geom_path(data=lines,aes(x=x,y=y,colour=group,group=segment),linewidth=lw)+
      geom_point(data=z,aes(x=x,y=y,colour=group,shape=group),size=if(faceted) dot*.8 else dot,stroke=0)+
      (if(faceted) scale_shape_manual(values=rep(c(16,17,15,18),length.out=length(groups)),guide="none") else group_shape())
    cap <- paste("Observed group means with sample SD when at least two units were measured.",
                 "Lines connect adjacent group means. No model fitted.")
    roles <- list(interval=1,lines=2,points=3)
  } else {
    alpha <- min(.87,.36+5/length(unique(z$id)))
    p <- p+geom_path(data=lines,aes(x=x,y=y,colour=group,group=segment),linewidth=lw*.8,alpha=alpha)+
      geom_point(data=z,aes(x=x,y=y,colour=group),stroke=0,size=dot*.56,alpha=min(1,alpha+.18))
    cap <- paste0("One trajectory per ",o$id,". ",if(view=="delta")paste0("Change from ",baseline,". ") else "",
                  "Only adjacent observations are connected. No interpolation or model fit.")
    roles <- list(lines=1,points=2)
  }
  if(faceted) {
    labels <- if(all(grepl("^[0-9]+$",groups))) paste(o$group_label %||% o$group,groups) else groups
    nc <- panel_grid(labels,1.3,20,28,22)
    p <- p+facet_wrap(vars(group),ncol=nc,labeller=as_labeller(setNames(labels,groups)))
  }
  p <- p+group_colour(!faceted)
  p <- p+coord_cartesian(xlim=range(visits))
  if(length(visits)<=7 && min(diff(visits))/diff(range(visits))*(W-24)/(if(faceted)nc else 1)>max(size_text(visits))+1)
    p <- p+scale_x_continuous(breaks=visits)
  res(p,cap,roles,visits=I(visits),excluded=missing)
}
