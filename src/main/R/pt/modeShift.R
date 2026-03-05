#####

# read in the two trip csv files

# C:\Users\tomal\Documents\matsim\analysis\csv\bus6or7\2bph

trips2bph <- read.csv2("~/matsim/analysis/csv/bus6or7/2bph/output_trips.csv")
trips6bph <- read.csv2("~/matsim/analysis/csv/bus6or7/6bph/output_trips.csv")

trips2bph <- trips2bph %>% mutate(bus_frequency = "every30mins") %>% 
  select("person","trip_number", "bus_frequency", "modes") 
trips6bph <- trips6bph %>% mutate(bus_frequency = "every10mins") %>% 
  select("person","trip_number", "bus_frequency", "modes")

modeShift <- rbind(trips2bph, trips6bph) %>% 
  mutate(modes = ifelse(as.character(modes) == "walk-pt-walk" | as.character(modes) == "walk-walk-pt-walk" , 
                        "pt", as.character(modes))) %>% select(person, trip_number, bus_frequency, modes) 

modeShift <- modeShift %>% group_by(bus_frequency, modes) %>% summarise(count = n())

percentModeShift <- 
  modeShift %>%
  group_by(bus_frequency, modes) %>%
  summarise(count = n()) %>% 
  mutate(per =  100 *count/sum(count)) %>% 
  ungroup() %>% 
  select(-count) %>% 
  pivot_wider(names_from = bus_frequency, values_from = per) %>% 
  mutate(change = round(every10mins - every30mins, 2))

p <- ggplot(percentModeShift, aes(fill=modes, y=change, x=modes)) + 
  geom_bar(stat='identity')  +
  scale_fill_brewer(palette="Set1") +
  theme_ipsum() +
  theme(legend.position = "top") +
  ylab("forecast percentage change in trips per day") +
  labs(fill = "")+
  theme(legend.position="none")
  xlab("")
  
ggsave("percentModeShift.jpg", p)

p <- ggplot(modeShift, aes(fill=modes, y=count, x=bus_frequency)) + 
  geom_bar(position='dodge', stat='identity')  +
  scale_fill_brewer(palette="Set1") +
  theme_ipsum() +
  theme(legend.position = "top") +
  ylab("forecasted trips per day") +
  labs(fill = "")+
  xlab("bus frequency")

ggsave("modeShift.jpg", p)

p <- ggplotly(p)

htmlwidgets::saveWidget(p, "~/matsim/analysis/rScript/pt/passengersBPH.html")

##################################

trips2bph <- trips2bph %>% 
  mutate(mode_2bph = ifelse(as.character(modes) == "walk-pt-walk" | as.character(modes) == "walk-walk-pt-walk" , 
                        "pt", as.character(modes))) %>% select(person, trip_number, mode_2bph) 


trips6bph <- trips6bph %>% 
  mutate(mode_6bph = ifelse(as.character(modes) == "walk-pt-walk" | as.character(modes) == "walk-walk-pt-walk" , 
                        "pt", as.character(modes))) %>% select(person, trip_number, mode_6bph) 

modeShift <- left_join(trips2bph, trips6bph, by = c("person", "trip_number")) 



trips2bph %>% group_by(mode_2bph) %>% summarise(count = n())

trips6bph %>% group_by(mode_6bph) %>% summarise(count = n())



