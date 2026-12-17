# Execute only in a new adapter directory with data.csv and settings.json.
suppressPackageStartupMessages({library(Seurat);library(ggplot2);library(jsonlite)})
s <- fromJSON('settings.json')
options(digits=16)
stage <- commandArgs(trailingOnly=TRUE)[1]
check <- function(x) if(!isTRUE(x))stop("Input or Seurat object mismatch")
if(stage=="build"){
 d <- read.csv('data.csv',check.names=FALSE,colClasses="character")
 ids <- d[[s$id]]
 check(!anyNA(ids) && !anyDuplicated(ids))
 g <- factor(d[[s$group]], levels=unique(d[[s$group]]))
 mat <- t(vapply(s$features,function(f)as.numeric(d[[f]]),numeric(nrow(d))))
 colnames(mat) <- ids
 check(!anyNA(g) && all(is.finite(mat)) && all(mat>=0))
 if(s$layer=="umi"){
  depth <- as.numeric(d[[s$total]])
  check(all(is.finite(depth)) && all(depth>0) && all(colSums(mat)<=depth))
  mat <- log1p(sweep(mat,2,depth,"/")*10000)
 }else check(s$layer=="ln1p_cp10k")
 assay <- CreateAssayObject(data=Matrix::Matrix(mat,sparse=TRUE))
 obj <- CreateSeuratObject(counts=assay,project="BFW")
 Idents(obj) <- g
 xy <- cbind(UMAP_1=as.numeric(d[[s$x]]),UMAP_2=as.numeric(d[[s$y]]))
 rownames(xy) <- ids
 check(all(is.finite(xy)))
 obj[["umap"]] <- CreateDimReducObject(embeddings=xy,key="UMAP_",assay="RNA")
 saveRDS(obj,"map.rds")
}else{
 check(stage=="check")
 obj <- readRDS("map.rds")
 xy <- Embeddings(obj,"umap")
 check(identical(rownames(xy),colnames(obj)))
 write.csv(data.frame(id=rownames(xy),group=as.character(Idents(obj)),x=xy[,1],y=xy[,2]),"embedding.csv",row.names=FALSE)
 a <- DotPlot(obj,features=s$features,scale=FALSE,scale.by="size",dot.min=0)
 u <- a$data
 write.csv(u,'summaries.csv',row.names=FALSE)
 # Seurat returns mean back-transformed abundance. Use true zero area for 0%.
 p <- ggplot(u,aes(features.plot,id,size=pct.exp,colour=log1p(avg.exp)))+
   geom_point(shape=16,stroke=0)+scale_size_area(max_size=5,limits=c(0,100),breaks=c(25,50,75,100))+
   scale_colour_gradient(low="#EBDBCF",high="#922954")+
   labs(size="Detected (%)",colour="ln(1 + mean CP10k)",x=NULL,y=NULL)+
   theme_classic(base_size=10,base_family="Arial")+theme(axis.text=element_text(colour="black"),axis.text.x=element_text(angle=50,hjust=1),axis.ticks=element_blank(),axis.line=element_blank())
 sizes <- ggplot_build(p)$data[[1]]$size
 check(max(abs((sizes/5)^2-u$pct.exp/100))<1e-7)
 write.csv(data.frame(area=(sizes/5)^2),"areas.csv",row.names=FALSE)
 saveRDS(p,'markers.rds')
 ggsave("markers.png",p,width=176,height=max(86,6*length(levels(Idents(obj)))+32),units="mm",dpi=450,bg="white")
 ggsave("markers.pdf",p,width=176,height=max(86,6*length(levels(Idents(obj)))+32),units="mm",device=cairo_pdf,bg="white")
 writeLines(capture.output(sessionInfo()),"session.txt")
}
