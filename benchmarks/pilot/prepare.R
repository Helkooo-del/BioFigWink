# Use only the upstream files checked by prepare.py.
args <- commandArgs(trailingOnly=TRUE)
root <- args[1]
save_table <- function(x, name) {
    write.csv(x, file.path(root,name), row.names=FALSE, na="")
}
save_table(datasets::sleep[c(20:11,1:10),], 'sleep.csv')
for (name in c("5","hall")) {
    env <- new.env()
    keys <- load(file.path(root,paste0(name,".rda")), envir=env)
    stopifnot(length(keys)==1)
    x <- env[[keys]]
    stopifnot(all(c("time","gl","id") %in% names(x)), inherits(x$time,"POSIXct"))
    ids <- sort(unique(as.character(x$id)),method="radix")[1:3]
    traces <- lapply(seq_along(ids),function(k){
        a <- x[x$id==ids[k],]
        sec <- as.numeric(a$time)
        stopifnot(!anyNA(sec))
        t <- (sec - min(sec))/3600
        data.frame(subject=paste0("S",k),hours=t,glucose=a$gl)[t<24,]
    })
    save_table(do.call(rbind,traces),paste0("cgm",name,".csv"))
}
