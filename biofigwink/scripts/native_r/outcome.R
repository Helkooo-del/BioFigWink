# Survival, observed risks and diagnostic discrimination.
draw_survival <- function() {
  name <- o$time %||% o$x %||% "days"
  status <- o$event %||% o$y %||% "event"
  z <- data.frame(id=ids(default="id"),x=num(field(name),name),event=num(field(status),status),
                  group=select_groups(default="arm"))
  check(all(z$x>=0) && max(z$x)>0 && all(z$event %in% 0:1),
        "Only nonnegative follow-up with one event type (1) and right censoring (0) is supported")
  set_groups(z$group)
  follow <- o$xlabel %||% if(name=="days") "Time (days)" else if(!is.null(o$unit)) paste0("Time (",o$unit,")") else name
  f <- do.call(rbind,lapply(groups,function(g) {
    q <- z[z$group==g,]
    fit <- survival::survfit(survival::Surv(x,event)~1,data=q,conf.int=FALSE,timefix=FALSE)
    data.frame(group=g,x=c(0,fit$time),y=c(1,fit$surv),n=c(nrow(q),fit$n.risk),
               event=c(0,fit$n.event),censor=c(0,fit$n.censor),start=c(TRUE,rep(FALSE,length(fit$time))))
  }))
  f$series <- match(f$group,groups)
  censors <- f[f$censor>0,]
  ticks <- if(is.null(o$ticks)) pretty(c(0,max(z$x)),n=5) else num(o$ticks,"risk ticks")
  if(is.null(o$ticks)) ticks <- ticks[ticks>=0 & ticks<=max(z$x)]
  check(length(ticks)>1 && min(ticks)>=0 && !is.unsorted(ticks,strictly=TRUE),"Risk ticks must increase from a nonnegative time")
  limits <- c(0,max(z$x,ticks))
  scale_t <- scale_x_continuous(breaks=ticks,limits=limits,expand=expansion(mult=c(.035,.04)))
  p <- ggplot()+make_theme()+
    geom_step(data=f,aes(x=x,y=y,colour=group,group=series,linetype=group),linewidth=lw*1.15,direction="hv")+
    geom_point(data=censors,aes(x=x,y=y,colour=group),size=dot*.89,stroke=.43,shape=3,show.legend=FALSE)+
    scale_linetype_manual(name=NULL,values=setNames(rep(c("solid","42","22","62","31","13"),length.out=length(groups)),groups),
                          limits=groups,guide=if(length(groups)>1)leg() else "none")+
    scale_t+scale_y_continuous(limits=c(0,1),breaks=seq(0,1,.25),expand=expansion(mult=c(.035,.04)))+
    group_colour()+labs(x=follow,y="Survival probability")
  cap <- paste0("Kaplan–Meier survival by ",o$group %||% "arm",". Plus signs mark times with right censoring. ",
                same_names(groups,as.integer(table(factor(z$group,levels=groups)))),".")
  roles <- list(survival=1,censors=2)
  if(view=="risk") {
    risk <- do.call(rbind,lapply(groups,function(g) data.frame(group=g,x=ticks,
      n=vapply(ticks,function(t) sum(z$group==g & z$x>=t),integer(1)))))
    risk$line <- length(groups)+1-match(risk$group,groups)
    table <- ggplot()+make_theme()+blank_panel()+
      geom_text(data=risk,aes(x=x,y=line,label=n),family="Arial",size=fs/2.845)+scale_t+
      scale_y_continuous(breaks=seq_along(groups),labels=rev(groups),expand=expansion(add=.52))+
      theme(axis.text.x=element_blank(),plot.margin=margin(0,4,2.5,3,"mm"),plot.title=element_text(size=fs+.25,hjust=0))+
      labs(title="Number at risk",x=NULL,y=NULL)
    p <- p+theme(plot.margin=margin(2.5,4,2,3,"mm"))
    p <- patchwork::wrap_plots(p,table,ncol=1,heights=unit.c(unit(1,"null"),unit(length(groups)*4.4,"mm")))
    cap <- paste(cap,"Counts are taken just before each time, including events and censoring at that time.")
    roles$risk <- 1
  }
  res(p,cap,roles,time_label=follow,ticks=I(ticks))
}
class_outcomes <- function() {
  if(!is.null(o$id)) ids()
  y <- key(field(o$y %||% "y"),"outcome")
  pos <- as.character(o$positive %||% "1")
  check(length(unique(y))<=2 && (all(y %in% c("0","1")) || pos %in% y),
        "Specify the positive class for a binary response")
  if(all(y %in% c("0","1"))) check(pos %in% c("0","1"),"Invalid binary positive class")
  as.integer(y==pos)
}
draw_forest <- function() {
  z <- data.frame(group=select_groups(default="group"),event=class_outcomes())
  set_groups(z$group)
  s <- do.call(rbind,lapply(groups,function(g) {
    events <- z$event[z$group==g]
    data.frame(group=g,n=length(events),event=sum(events))
  }))
  h <- 1.96^2/s$n
  s$y <- s$event/s$n
  centre <- (s$y+h/2)/(1+h)
  half <- 1.96*sqrt(s$y*(1-s$y)/s$n+h/(4*s$n))/(1+h)
  s$low <- ifelse(s$event==0,0,pmax(0,centre-half))
  s$high <- ifelse(s$event==s$n,1,pmin(1,centre+half))
  s$line <- length(groups)+1-match(s$group,groups)
  # Exposure totals give each interval its denominator.
  group_labels <- paste0(s$group,"  (",s$event,"/",s$n,")")
  if(is.null(job$height_mm)) H <<- max(37,22+6*length(groups))
  p <- ggplot()+make_theme()+
    geom_errorbar(data=s,aes(y=line,xmin=low,xmax=high),width=.21,orientation="y",linewidth=lw,colour="#424750")+
    geom_point(data=s,aes(x=y,y=line),size=dot*1.18,stroke=0,colour=colours[1],shape=15)+
    scale_x_continuous(limits=c(0,1),breaks=seq(0,1,.25),expand=expansion(mult=.023))+
    scale_y_continuous(breaks=seq_along(groups),labels=rev(group_labels),expand=expansion(add=.56))+
    theme(axis.line.y=element_blank(),axis.ticks.y=element_blank())+
    labs(y=NULL,x=o$xlabel %||% "Observed proportion (95% CI)")
  res(p,"Observed events / total in each stratum. Two-sided 95% Wilson score intervals (z = 1.96).",
      list(interval=1,points=2),positive=o$positive %||% 1)
}
draw_roc <- function() {
  y <- class_outcomes()
  check(length(unique(y))==2,"ROC requires both positive and negative outcomes")
  score <- num(field(o$score %||% o$x %||% "score"),"score")
  dir <- o$direction %||% "higher"
  check(dir %in% c("higher","lower"),"Specify higher or lower scores as the positive direction")
  ord <- order(score,decreasing=dir=="higher")
  end <- !duplicated(score[ord],fromLast=TRUE)
  z <- data.frame(threshold=c(NA,score[ord][end]),x=c(0,cumsum(1-y[ord])[end]/sum(1-y)),
                  y=c(0,cumsum(y[ord])[end]/sum(y)))
  cap <- paste0("Positive class = ",o$positive %||% 1,". ",sum(y)," positive and ",sum(1-y),
                " negative observations. ",if(dir=="higher")"Higher" else "Lower"," scores indicate the positive class. Ties are grouped.")
  p <- ggplot()+make_theme()+
    geom_abline(slope=1,intercept=0,linewidth=axisw,linetype="dashed",colour="#737881")+
    geom_path(data=z,aes(x=x,y=y),colour=colours[1],linewidth=lw*1.18)+
    scale_x_continuous(breaks=seq(0,1,.25),expand=expansion(mult=.014))+
    scale_y_continuous(breaks=seq(0,1,.25),expand=expansion(mult=.014))+
    labs(x="False positive rate",y="Sensitivity")+coord_equal()
  roles <- list(path=2)
  if(!is.null(o$cutoff)) {
    cut <- num(o$cutoff,"cutoff")
    check(length(cut)==1,"One threshold per ROC")
    pred <- if(dir=="higher")score>=cut else score<=cut
    pt <- data.frame(x=mean(pred[y==0]),y=mean(pred[y==1]),threshold=cut)
    label <- paste("Score",if(dir=="higher")"≥" else "≤",cut)
    p <- p+geom_point(data=pt,aes(x=x,y=y,colour="threshold"),size=dot*1.3,shape=16,stroke=0)+
      scale_colour_manual(name=NULL,values=c(threshold=colours[2]),labels=label)
    cap <- paste0(cap," Marked threshold, ",label,".")
    roles$threshold <- 3
  }
  res(p,cap,roles,direction=dir,positive=o$positive %||% 1)
}
read_outcome <- function(p,info,data,layer,check_group) {
  if(family=="survival") {
    z <- data("survival")
    a <- layer("survival")
    check_group(a,z)
    equal(a$x,z$x,"Kaplan-Meier time")
    equal(a$y,z$y,"Kaplan-Meier probability")
    equal(layer("censors")$x,a$x[z$censor>0],"censor time")
    equal(layer("censors")$y,a$y[z$censor>0],"censor probability")
    out <- data.frame(group=z$group,x=a$x,y=a$y,n=z$n,event=z$event,censor=z$censor)
    q <- list(records=out[!z$start,])
    if(view=="risk") {
      b <- capture_plot(p[[2]])[[1]]
      raw <- p[[2]]$layers[[1]]$data
      equal(b$label,raw$n,"risk set")
      equal(b$x,raw$x,"risk times")
      q$risk_layer <- b
      q$risk <- data.frame(group=rev(info$groups)[round(b$y)],x=b$x,n=as.integer(b$label))
    }
    return(q)
  }
  if(family=="forest") {
    z <- data("points")
    a <- layer("points")
    b <- layer("interval")
    equal(a$y,b$y,"stratum positions")
    return(list(records=data.frame(group=rev(info$groups)[round(a$y)],n=z$n,event=z$event,
                                   y=a$x,low=b$xmin,high=b$xmax)))
  }
  z <- data("path")
  a <- layer("path")
  list(records=data.frame(threshold=z$threshold,x=a$x,y=a$y))
}
