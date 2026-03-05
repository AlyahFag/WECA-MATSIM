
sLinks <- sample_n(links, 50000)

q <- ggplot(sLinks) + 
  geom_sf(aes(),size=0.1, lineend = "round", color = "#dddddd" ) +
  labs(title = title,
       subtitle = "sample of links")

q <- q+geom_sf(data = myPop,aes(colour=activity), size = 0.1, alpha = 0.2)

q <- q+theme_light()
q <- q + guides(colour = guide_legend(override.aes = list(size = 3, alpha = 0.6)))
q
