# Read the restored R object. The public record is indexed by source keys from
# each native layer, with coordinates, intervals and encodings from ggplot_build.
capture_plot <- function(z) {
  b <- ggplot_build(z)
  lapply(b$data,function(x) {
    x$PANEL <- as.integer(x$PANEL)
    x
  })
}
extract_layers <- function(p,info) {
  if(family=="cluster") return(read_heat(p,info))
  risk <- family=="survival" && view=="risk"
  main <- if(risk)p[[1]] else p
  built <- capture_plot(main)
  r <- info$roles
  input <- function(name) main$layers[[r[[name]]]]$data
  layer <- function(name) built[[r[[name]]]]
  data <- function(name) {
    z <- input(name)
    a <- layer(name)
    check(nrow(z)==nrow(a),paste("Cardinality mismatch:",name))
    z
  }
  check_group <- function(a,z,aes="colour") {
    equal(toupper(a[[aes]]),toupper(unlist(info$palette,use.names=TRUE)[z$group]),paste(aes,"group"))
  }
  read <- list()
  if(family=="column") {
    z <- data("interval")
    a <- layer("interval")
    m <- layer("centre")
    equal(a$x,z$x,"stem x")
    equal((m$x+m$xend)/2,a$x,"centre x")
    equal(m$y,m$yend,"centre y")
    records <- data.frame(group=z$group,n=z$n,y=m$y,low=a$ymin,high=a$ymax)
    z <- data("points")
    a <- layer("points")
    check_group(a,z)
    check(all(abs(a$x-match(z$group,info$groups))<.5),"Point crosses groups")
    read$points <- data.frame(group=z$group,id=z$id,x=a$x,y=a$y)
  } else if(family=="paired") {
    if(view=="slope") {
      z <- data("pairs")
      a <- layer("pairs")
      equal(a$y,layer("before")$y,"matched baseline")
      equal(a$yend,layer("after")$y,"matched follow-up")
      records <- data.frame(id=z$id,x=a$y,y=a$yend,delta=a$yend-a$y)
    } else {
      z <- data("bars")
      a <- layer("bars")
      equal(a$x,z$rank,"pair rank")
      records <- data.frame(id=z$id,x=z$x,y=z$y,delta=a$y)
    }
  } else if(family=="grouped") {
    if(view=="contrast") {
      z <- data("contrast")
      a <- layer("contrast")
      records <- data.frame(x=info$levels[round(a$x)],n1=z$n1,n2=z$n2,y=a$y)
    } else {
      key <- if(view=="bars")"bars" else "points"
      z <- data(key)
      a <- layer(key)
      equal(z$position,a$x,"factor position")
      check_group(a,z,if(view=="bars")"fill" else "colour")
      records <- data.frame(group=z$group,x=z$x,n=z$n,y=a$y,low=NA_real_,high=NA_real_)
      if(view=="bars") {
        b <- layer("interval")
        equal(b$x,a$x,"group interval")
        records$low <- b$ymin
        records$high <- b$ymax
      }
    }
  } else if(family %in% c("trajectory","dose")) {
    z <- data("points")
    a <- layer("points")
    check_group(a,z)
    equal(a$x,z$x,"observed abscissae")
    records <- data.frame(group=z$group,x=a$x,y=a$y,segment=z$segment)
    paths <- layer("lines")
    raw <- input("lines")
    equal(paths$x,raw$x,"path x")
    equal(paths$y,raw$y,"path y")
    equal(as.integer(factor(raw$segment)),paths$group,"path segment")
    if(view %in% c("mean","response")) {
      b <- layer("interval")
      equal(b$x,a$x,"visit interval")
      records$n <- z$n
      records$low <- b$ymin
      records$high <- b$ymax
    } else records$id <- z$id
  } else if(family %in% c("identity","feature","markers","composition","volcano")) {
    records <- read_omics(info,data,layer,check_group)
  } else {
    q <- read_outcome(p,info,data,layer,check_group)
    records <- q$records
    if(risk) {
      built$risk <- q$risk_layer
      read$risk <- q$risk
    }
  }
  read$records <- records
  list(layers=built,read=read)
}
