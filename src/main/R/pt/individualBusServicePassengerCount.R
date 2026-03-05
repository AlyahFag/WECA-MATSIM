
source("~/matsim/analysis/rScript/pt/busEvents.R")

setwd("~/matsim/analysis/rScript/pt")

library(ggthemes)

# summary of daily bus boarding - passenger count per bus service

boardingCountPerBus <- event.BusBoarding %>% 
  #filter(routeDescription == "6_Kingswood") %>% 
  group_by(vehicle, routeDescription) %>% summarise(boardings = n())

## get bus start times

boardingCountPerBus <- boardingCountPerBus %>% 
  left_join(event.TransitDriverStarts %>% select(vehicleId, time), by = c("vehicle" = "vehicleId"))

boardingCountPerBusBPH <- boardingCountPerBus %>% mutate(bus_frequency = "10mins")

saveRDS(boardingCountPerBusBPH, "boardingCountPerBus6bph.rds")



boardingCountPerBusPlot <- boardingCountPerBus %>% 
  mutate(time = as_hms(time)) %>% 
  ggplot(aes(x = time, y = boardings), colour = "blue") +
  geom_point() +
  geom_line() +
  facet_wrap(~routeDescription, nrow = 2) +
  xlab("bus starting time") +
  ylab("total passenger boardings") +
  labs(color = "")+
  theme(legend.position = "top") +
  theme_fivethirtyeight()

ggsave("boardingCountPerBusPlot.jpg", boardingCountPerBusPlot)




