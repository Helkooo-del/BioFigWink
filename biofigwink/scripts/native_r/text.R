# Windows Cairo does not fall back to a Chinese face when Arial lacks glyphs.
# Split text into script runs on the native grid device. This preserves editable
# text in SVG and PDF and leaves numerical glyphs, signs and Greek in Arial.
cjk <- function(text) grepl("[\u2e80-\u9fff\uf900-\ufaff\uff01-\uff65]",text,perl=TRUE)
resolve_fonts <- function(g) {
  if(length(g$grobs)) g$grobs <- lapply(g$grobs,resolve_fonts)
  if(length(g$children)) {
    for(j in seq_along(g$children)) g$children[[j]] <- resolve_fonts(g$children[[j]])
  }
  if(!inherits(g,"text") || !is.character(g$label) || !any(cjk(g$label))) return(g)
  check(grepl("simsun",basename(systemfonts::match_fonts("SimSun")$path),ignore.case=TRUE),
        "Chinese labels require SimSun")
  parts <- list()
  pick <- function(v,i) v[1+(i-1)%%length(v)]
  for(i in seq_along(g$label)) {
    gp <- g$gp
    for(key in names(gp)) if(length(gp[[key]])>1) gp[[key]] <- pick(gp[[key]],i)
    sz <- gp$fontsize %||% 8
    rot <- pick(g$rot,i)
    theta <- rot*pi/180
    hj <- pick(g$hjust %||% .5,i)
    vj <- pick(g$vjust %||% .5,i)
    lines <- strsplit(g$label[i],"\n",fixed=TRUE)[[1]]
    for(row in seq_along(lines)) {
      chars <- strsplit(lines[row],"",fixed=TRUE)[[1]]
      if(!length(chars)) next
      is_cn <- cjk(chars)
      run <- cumsum(c(TRUE,diff(is_cn)!=0))
      pieces <- vapply(split(chars,run),paste,character(1),collapse="")
      faces <- ifelse(cjk(pieces),"SimSun","Arial")
      widths <- systemfonts::string_width(pieces,family=faces,size=sz,res=720)/720*25.4
      along <- c(0,cumsum(widths))-sum(widths)*hj
      across <- ((length(lines)-1)*(1-vj)-row+1)*sz*(gp$lineheight %||% 1)*25.4/72
      for(j in seq_along(pieces)) {
        gp$fontfamily <- faces[j]
        x <- pick(g$x,i)+unit(along[j]*cos(theta)-across*sin(theta),"mm")
        y <- pick(g$y,i)+unit(along[j]*sin(theta)+across*cos(theta),"mm")
        parts[[length(parts)+1]] <- textGrob(unname(pieces[j]),x=x,y=y,hjust=0,vjust=vj,rot=rot,gp=gp)
      }
    }
  }
  gTree(name=g$name,vp=g$vp,children=do.call(gList,parts))
}
draw_native <- function(p,info) {
  if(family=="cluster") return(draw_heat(p))
  visible <- c(unlist(o,use.names=FALSE),info$groups,info$donors,info$levels,info$features)
  if(!any(cjk(as.character(visible)))) return(print(p))
  grid.newpage()
  object <- if(inherits(p,"patchwork")) patchwork::patchworkGrob(p) else ggplotGrob(p)
  grid.draw(resolve_fonts(object))
}
