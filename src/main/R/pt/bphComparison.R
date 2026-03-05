
setwd("~/matsim/analysis/rScript/pt")
library("RColorBrewer")  

#freq1 <- readRDS("boardingCount1bph.rds")
freq2 <- readRDS("boardingCount2bph.rds")
freq4 <- readRDS("boardingCount4bph.rds")

freq6 <- readRDS("boardingCount6bph.rds")

bph <- rbind(freq2, freq4, freq6)

bph %>% group_by(bus_frequency) %>% summarise(totalBoardings = sum(boardings))


freq2 <- readRDS("boardingCountPerBus2bph.rds")
freq4 <- readRDS("boardingCountPerBus4bph.rds")
freq6 <- readRDS("boardingCountPerBus6bph.rds")

bph <- rbind(freq2, freq4, freq6)

bph <- bph %>% group_by(bus_frequency, routeDescription) %>% summarise(totalBoardings = sum(boardings)) 

p <- ggplot(bph, aes(fill=routeDescription, y=totalBoardings, x=bus_frequency)) + 
  geom_bar(position='dodge', stat='identity')  +
  scale_fill_brewer(palette="Paired") +
  theme_ipsum() +
  theme(legend.position = "top") +
  ylab("passengers boarding per day") +
  labs(fill = "")+
  xlab("bus frequency")

p <- ggplotly(p)

htmlwidgets::saveWidget(p, "~/matsim/analysis/rScript/pt/passengersBPH.html")



