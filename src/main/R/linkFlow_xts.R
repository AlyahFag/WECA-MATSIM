############
##For Sample
############
e.links <- sample_n(event.enteredLink, 1000)
times <- e.links$time
times <- as.POSIXct(paste0("10-7-1980",times), format = "%d-%m-%Y %H:%M:%S")
e.links <- xts(e.links, order.by = times)
################
##For Whole Set
################
times <- event.enteredLink$time
times <- as.POSIXct(paste0("10-7-1980",times), format = "%d-%m-%Y %H:%M:%S")

e.links <- xts(event.enteredLink, order.by = times)

##############
##For One Link xts
##############
e.links <- event.enteredLink #%>% mutate(flow = 1)
times <- e.links$time
times <- as.POSIXct(paste0("10-7-1980",times), format = "%d-%m-%Y %H:%M:%S")
e.links <- xts(e.links[,3], order.by = times)

# vector of times
timeVector <- seq.POSIXt(as.POSIXct("1980-07-10 08:00:00"), 
                                               as.POSIXct("1980-07-10 08:59:59"), 
                                               by = "15 min")
                        


#get 8-9am only
#e.links <- event.enteredLink %>% filter(link == "L080BE")
eight <- e.links["1980-07-10 08:00/1980-07-10 08:59:59"]
#eight_period <- to.period(eight, period = "minutes",k = 15 ,OHLC = FALSE, indexAt = "firstof")

eight_split <- split(eight[,1], f = "minutes", k = 15)
eight_split_count <- lapply(eight_split, FUN = function(x) {
  apply(x, 2, table) 
})

eight_15mins <- as.xts(as.numeric(eight_split_count), order.by = timeVector)
#################
## for One Link 2 xts
#################
e.links <- event.enteredLink %>% filter(link == "L080BE")
times <- e.links$time
times <- as.POSIXct(paste0("10-7-1980",times), format = "%d-%m-%Y %H:%M:%S")
e.links <- xts(e.links[,3], order.by = times)

miss <- xts(matrix(1*NA,1,NCOL(e.links)), first(index(e.links))-60)
s <- rbind(miss,s)
s <- na.locf(s, fromLast=TRUE)



timeVector <- seq.POSIXt(as.POSIXct("1980-07-10 00:00:00"), 
                         as.POSIXct("1980-07-10 23:59:59"), 
                         by = "15 min")
link_split <- split(e.links[,1], f = "minutes", k = 15)
link_split_count <- lapply(link_split, FUN = function(x) {
  apply(x, 2, table) 
})

link_15mins <- as.xts(as.numeric(link_split_count), order.by = timeVector)


event.enteredLink %>% group_by(link) %>%  tally() %>% arrange(-n)