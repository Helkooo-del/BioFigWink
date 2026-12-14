# Public development data only. Run with an empty or previously prepared data directory.
args <- commandArgs(trailingOnly=TRUE)
stopifnot(length(args)==1L)
dir.create(args[1],recursive=TRUE,showWarnings=FALSE)
write <- function(df,file) write.csv(df,file.path(args[1],paste0(file,".csv")),row.names=FALSE)
suppressPackageStartupMessages(library(survival))
stopifnot(all(lung$status %in% 1:2),all(veteran$status %in% 0:1))
write(data.frame(id=seq_len(nrow(lung)),days=lung$time,event=lung$status-1L,
      arm=c("Male","Female")[lung$sex]),"lung")
write(data.frame(id=seq_len(nrow(veteran)),days=veteran$time,event=veteran$status,
      arm=c("Standard","Test")[veteran$trt]),"veteran")
for (file in c("lung","veteran")) {
  df <- read.csv(file.path(args[1],paste0(file,".csv")))
  rows <- lapply(split(df,df$arm),function(z) {
    fit <- survfit(Surv(days,event)~1,data=z)
    data.frame(arm=z$arm[1],time=fit$time,at_risk=fit$n.risk,events=fit$n.event,survival=fit$surv)
  })
  write(do.call(rbind,rows),paste0(file,"-check"))
}
write(datasets::Orange,"orange")
write(datasets::iris,"iris")
suppressPackageStartupMessages(library(DESeq2))
folder <- system.file("extdata",package="DESeq2")
y <- as.matrix(read.delim(gzfile(file.path(folder,"pasilla_gene_counts.tsv.gz")),row.names=1))
m <- read.csv(file.path(folder,"pasilla_sample_annotation.csv"),row.names=1)
rownames(m) <- sub("fb$","",rownames(m))
stopifnot(setequal(rownames(m),colnames(y)),!anyDuplicated(rownames(y)))
m <- m[colnames(y),,drop=FALSE]
m$condition <- factor(m$condition,levels=c("untreated","treated"))
m$type <- factor(m$type)
dds <- DESeq(DESeqDataSetFromMatrix(y,m,~type+condition))
result <- results(dds,contrast=c("condition","treated","untreated"),alpha=0.05)
tab <- data.frame(id=rownames(result),symbol=rownames(result),as.data.frame(result))
write(tab,"pasilla")
sel <- order(tab$padj,tab$id,na.last=NA)[1:16]
write(data.frame(id=tab$id[sel],counts(dds,normalized=TRUE)[sel,]),"pasilla-heat")
write(data.frame(Run=rownames(m),dex=m$condition,type=m$type),"pasilla-libraries")
writeLines(capture.output(sessionInfo()),file.path(args[1],"R-session.txt"))
