source("~/matsim/analysis/rScript/pt/boardingCount.R")

library(plotly)

mapboxToken <- paste(readLines("~/mapbox/token.txt"), collapse="")
Sys.setenv("MAPBOX_TOKEN" = mapboxToken)


#CRS
boardingCount <- st_set_crs(boardingCount,27700)
boardingCount <- st_transform(boardingCount,4326)

fontFamily <- "Arial"

p <- plot_mapbox(boardingCount, 
                 color = ~name,
                 size = ~boardings,
                 #alpha = 0.5,
                 #color = ~boardings,
                 #Choosing the range of the bubbles' sizes:
                 sizes = c(50, 1000),
                # marker = list(sizeRef = 1000, opacity = 0.5, sizemode = 'diameter'),
                 hoverinfo = "text",
                 text = ~paste(name,paste("passengers boarding per day: ",boardings) 
                               , sep = "<br />"))
p <- p %>% config(mapboxAccessToken = Sys.getenv("MAPBOX_TOKEN"),
                  displayModeBar = FALSE)

p <- partial_bundle(p)
htmlwidgets::saveWidget(p, "~/matsim/analysis/output/boardingCountBubble.html")





