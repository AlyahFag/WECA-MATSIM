

source("~/matsim/analysis/rScript/pt/busEvents.R")

setwd("~/matsim/analysis/rScript/pt")

# summary of daily bus boarding

boardingCount <- event.BusBoarding %>% group_by(facility) %>% summarise(boardings = n())

# function is the same as left_join except NAs are converted to 0s instead
left_join0 <- function(x, y, fill = 0L, ...){
  z <- left_join(x, y, ...)
  new_cols <- setdiff(names(z), names(x))
  z <- replace_na(z, setNames(as.list(rep(fill, length(new_cols))), new_cols))
  z
}

boardingCount <- stops %>% left_join0(boardingCount, by = c("stop_id"="facility"))

##
boardingCountBPH <- boardingCount %>% mutate(bus_frequency = "10mins")

saveRDS(boardingCountBPH, "boardingCount6bph.rds")
