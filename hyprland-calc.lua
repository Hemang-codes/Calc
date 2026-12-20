-- Add to ~/.config/hypr/hyprland.lua
hl.window_rule({
    name  = "calc-hypr",
    match = { class = "^(dev\\.calc\\.hypr)$" },

    float     = true,
    center    = true,
    size      = "400 480",
    no_shadow = true,
})
