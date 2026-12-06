# Gallery of the themes

Each theme draws the same chart: six synthetic trajectories (random numbers with a fixed seed),
a legend, a title and labelled axes. Choose one for all the figures with
`xv.set_theme("slides")`, for a block with `with xv.theme("dark"):`, or for one figure with
`theme="mono"`. `xv.list_themes()` lists the names.

The pictures of `paper` and `mono` use Latin Modern Roman when TeX provides it on the machine
that drew them, and the default font otherwise. Regenerate them with
`python -m tools.galerie_themes`.

## accessible

Okabe-Ito colours with markers and line styles, bold labels, strong contrast, larger text. (8 x 4.5 in; text 12 pt; line styles and markers as well as colours; background #ffffff.)

![The theme accessible](themes/accessible.png)

## dark

Light marks on a dark background, monospaced text, dotted grid, 8 in wide. (8 x 4.5 in; text 10 pt; colours only; background #15161a.)

![The theme dark](themes/dark.png)

## ggplot

In the manner of ggplot2: grey panel, white grid, no frame. (8 x 4.5 in; text 11 pt; colours only; background #ffffff.)

![The theme ggplot](themes/ggplot.png)

## minimal

One crimson accent and greys; no grid, no ticks, only a hairline under the data. (8 x 4.5 in; text 10 pt; colours only; background #ffffff.)

![The theme minimal](themes/minimal.png)

## mono

Black and white print: boxed axes, ticks inside, no grid; line styles and markers tell the series apart. (6.27 x 3.2 in; text 9 pt; line styles and markers as well as colours; background #ffffff.)

![The theme mono](themes/mono.png)

## paper

For a printed article: Latin Modern text, thin marks, 6.27 in wide. (6.27 x 3.2 in; text 9 pt; colours only; background #ffffff.)

![The theme paper](themes/paper.png)

## poster

For a poster: huge bold text, heavy navy frame, no grid, 12 in wide. (12 x 7 in; text 24 pt; colours only; background #ffffff.)

![The theme poster](themes/poster.png)

## press

For a newspaper or a website: cream page, serif text, bold left-aligned title, horizontal rules. (8 x 4.5 in; text 11 pt; colours only; background #fbf5e9.)

![The theme press](themes/press.png)

## screen

For a screen or a notebook: warm page, boxed axes, dashed grid, 8 in wide. (8 x 4.5 in; text 11 pt; colours only; background #f6f4ef.)

![The theme screen](themes/screen.png)

## slides

For a presentation: large bold text, thick bright lines, no frame, 10 in wide. (10 x 5.6 in; text 16 pt; colours only; background #ffffff.)

![The theme slides](themes/slides.png)
