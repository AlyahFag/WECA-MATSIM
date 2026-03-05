# make easy plan summariser for initial analysis.
library(tidyverse)
library(lubridate)
setwd("~/matsim/analysis")

myMatsimProject <- "WofE1"

eventsDF <- readRDS(paste0("events/xml/", myMatsimProject, "/eventsDF.Rdata"))

agentSampleSize <- 30

minuteBinSize <- 5


# trim the eventsDF down to relevant variables:
myEventsDF <- eventsDF %>% dplyr::filter(!is.na(person)) %>% 
  dplyr::select(time,type,person,link,legMode,vehicle,networkMode,actType,atStop,destinationStop) %>%
  dplyr::filter(!str_starts(person,"pt_bus"))

dummy2 <- myEventsDF %>% filter(person %in% sample(na.omit(unique(eventsDF$person)),agentSampleSize, replace = FALSE)) %>% 
  select(time,person,type,legMode,actType) %>% 
  dplyr::filter(type == "departure" | type == "actstart") %>% mutate(time = as.character(time)) %>% 
  mutate(time = paste0("1980-7-10 ", time)) %>% mutate(time = ymd_hms(time)) %>% 
  mutate(time = floor_date(time, unit= paste0(minuteBinSize," minute")))  

time2 <- seq(ymd_hms("1980-07-10 00:00:00"),ymd_hms("1980-07-11 00:00:00"),paste0(minuteBinSize," mins"))
myAgents <- na.omit(unique(dummy2$person))

time <- tibble( time = rep(time2,length(myAgents)),
                timeSeq = rep(1:length(time2), length(myAgents)),
                person = rep(myAgents, each = length(time2))
                
                             )# for joining

dummy2 <- full_join(time,dummy2, by = c("time","person")) # join full list of 'all times'
dummy2 <- unite(dummy2, activity, c(legMode,actType), na.rm = TRUE) # reduce mode and activity into one column
dummy2$activity[dummy2$time == ymd_hms("1980-07-10 00:00:00")] <- "home" # add a starting activity - always "home"
dummy2$activity[dummy2$activity == ""] <- NA


dummy2 <- transform(dummy2, activity = zoo::na.locf(activity))
dummy2 <- transform(dummy2, agent = person)
dummy2 <- dummy2 %>% select(time, timeSeq, agent, activity)

#dummy2 <- dummy2 %>% mutate(mode = activity) %>% naniar::replace_with_na(list(c("home","work","business")))

rm(time, agentSampleSize, myAgents, time2)
