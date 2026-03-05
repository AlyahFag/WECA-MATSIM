
#### make a heatmap in ggplot of agent activities and travel modes throughout the day
library(ggplot2)
library(lubridate)

#### set formatting/styling parameters...
fontFamily <- "Leelawadee UI Semilight"
textcol <- "grey40"
minTime <- ymd_hms("1980-07-10 06:00:00")
maxTime <- ymd_hms("1980-07-10 18:00:00")
modeColours <- c("business" = "grey90",
                 "car" = "#00a388",
                 "bike" = "#A8C545",
                 "education" = "grey90",
                 "escort" = "grey90",
                 "home" = "grey90",
                 "leisure" = "grey90",
                 "pt" = "#006ca3",
                 "pt interaction" = "#006ca3",
                 "shop" = "grey90",
                 "walk" = "#001ba3",
                 "work" = "grey90")

actColours <- c("business" = "#651962",
                "car" = "grey90",
                "bike" = "grey90",
                "education" = "#9b2764",
                "escort" = "#c8445f",
                "home" = "#e96b56",
                "leisure" = "#fc994f",
                "pt" = "grey90",
                "pt interaction" = "grey90",
                "shop" = "#ffc953",
                "walk" = "grey90",
                "work" = "#fafa6e")

#### heatmap using geom_tile: travel modes
t <- ggplot(dummy2, aes(time, agent))+
  geom_tile(aes(fill = activity), color="white", lwd=0.02)+
  scale_fill_manual(values = modeColours, breaks = c("car", "bike", "pt", "walk")) +
  guides(fill=guide_legend(title = element_blank()))+
  theme_bw() + theme_minimal()+
  scale_x_datetime(expand = c(0, 0), 
                   limits = c(minTime,maxTime), 
                   breaks = scales::date_breaks("1 hour"), 
                   labels=scales::date_format("%H:%M"))+
  scale_y_discrete(expand = c(0, 0))+
  labs(title = "Agent Activity Plans", subtitle = "(travel modes only)")+
  theme(title = element_text(family = fontFamily, 
                             size = 18, 
                             face = "plain",
                             color = textcol),
        
        axis.title = element_text(family = fontFamily, 
                                  size = 16, 
                                  face = "plain", 
                                  color = textcol), 
        axis.text.y = element_text(family = fontFamily, 
                                   size = 10,
                                   color = textcol,
                                   hjust = -0.3
        ),
        axis.text.x = element_text(family = fontFamily, 
                                   size = 12,
                                   color = textcol,
                                   angle = 0,
                                   vjust = 0),
        legend.text = element_text(family = fontFamily,
                                   color = textcol),
        legend.position = "top",
        legend.title = element_blank(),
        axis.title.y = element_text(margin = margin(t = 0, r = 25, b = 0, l = 25)),
        plot.margin = margin(r=30),
        panel.background = element_rect(fill = NA))

a <- ggplot(dummy2, aes(time, agent))+
  geom_tile(aes(fill = activity), color="white", lwd=0.02)+
  scale_fill_manual(values = actColours, breaks = c("business", "work","education", "escort", "home", "leisure", "shop")) +
  guides(fill=guide_legend(title = element_blank()))+
  theme_bw() + theme_minimal()+
  scale_x_datetime(expand = c(0, 0), 
                   limits = c(minTime,maxTime), 
                   breaks = scales::date_breaks("1 hour"), 
                   labels=scales::date_format("%H:%M"))+
  scale_y_discrete(expand = c(0, 0))+
  labs(title = "Agent Activity Plans", subtitle = "(agent activities only)")+
  theme(title = element_text(family = fontFamily, 
                             size = 18, 
                             face = "plain",
                             color = textcol),
        
        axis.title = element_text(family = fontFamily, 
                                  size = 16, 
                                  face = "plain", 
                                  color = textcol), 
        axis.text.y = element_text(family = fontFamily, 
                                   size = 10,
                                   color = textcol,
                                   hjust = -0.3
        ),
        axis.text.x = element_text(family = fontFamily, 
                                   size = 12,
                                   color = textcol,
                                   angle = 0,
                                   vjust = 0),
        legend.text = element_text(family = fontFamily,
                                   color = textcol),
        legend.position = "top",
        legend.title = element_blank(),
        axis.title.y = element_text(margin = margin(t = 0, r = 25, b = 0, l = 25)),
        plot.margin = margin(r=30),
        panel.background = element_rect(fill = NA))


a


#### save and remove unwanted objects
ggsave(t, filename= paste0("output/",myMatsimProject,"_agentModeHeatmap.png"), width = 11, height = 6)

ggsave(a, filename= paste0("output/",myMatsimProject,"_agentActivityHeatmap.png"), width = 11, height = 6)

rm(actColours, fontFamily, maxTime, minTime,  textcol, dummy2)




# plotly heatmap
library(catmaply)

source("~/matsim/analysis/rScript/getEventsDF.R")


dummy3 <- dummy2 %>% filter(activity %in% c("business", "work","education", "escort", "home", "leisure", "shop"))
dummy3 <- transform(dummy3, ID = as.numeric(factor(agent)))
dummy3 <- transform(dummy3, activityNum = as.numeric(factor(activity)))
dummy3 <- transform(dummy3, facAct = factor(activity))
dummy3 <- transform(dummy3, timeChar = str_sub( as.character(time), -8, -4))


# change agent ref names
myNames <- c("Arla", "Bryn","Cali", "Dawn", "Enid","Finn","Gino","Herb","Ivan","Jody","Kira","Lala","Mack","Niko","Olaf","Park","Roni","Shay","Toni","Urey","Vera","Walt","Xena","Yogi","Zuki")
ref <- data.frame(agent = unique(dummy3$agent), agentName = myNames[length(unique(dummy3$agent)):1])
dummy3 <- left_join(dummy3, ref, by = "agent")


saveRDS(dummy3, "~/matsim/analysis/websiteRmarkdown/Robj/agentActs.Rds")

#pal <- c('#66c2a5','#fc8d62','#8da0cb','#e78ac3','#a6d854','#ffd92f', "#ababab")
pal <- RColorBrewer::brewer.pal(12,"Paired")
#sec <- c("education", "escort","home", "leisure", "shop","work")
#actPalette <- leaflet::colorFactor(palette = pal, domain = sec)
#rm(pal,sec)

catmaply(dummy3,
         x = time,
         y = agent,
         y_order = ID,
         z = facAct,
         
         color_palette = pal,
         hover_template = paste(
           '<b>Agent</b>:', agent,
           '<br><b>Activity</b>:', activity,
           '<br><b>Time</b>:', timeChar,
           '<extra></extra>') )

#factor(unique(dummy3$activity))


#facAct <- factor(dummy3$activity)
facAct









