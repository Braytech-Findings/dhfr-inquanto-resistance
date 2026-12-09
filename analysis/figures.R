#!/usr/bin/env Rscript

suppressPackageStartupMessages({
  library(readr)
  library(dplyr)
  library(tidyr)
  library(ggplot2)
  library(scales)
  library(cowplot)
})

root <- normalizePath(".", mustWork = TRUE)
fig_dir <- file.path(root, "results", "figures")
if (!dir.exists(fig_dir)) dir.create(fig_dir, recursive = TRUE)

# Read the classical interaction table and endpoint summary
classical_tbl <- read_csv(file.path(root, "results", "tables", "classical_interaction_energies.csv"), show_col_types = FALSE)
endpoint_json <- jsonlite::fromJSON(file.path(root, "results", "tables", "endpoint.json"))

# Prepare a compact system-level summary
system_summary <- classical_tbl %>%
  filter(system_id %in% c("WT_TMP", "WT_4DTMP", "L28R_TMP", "L28R_4DTMP")) %>%
  group_by(system_id) %>%
  summarise(mean_energy = mean(interaction_energy_hartree, na.rm = TRUE), .groups = "drop") %>%
  mutate(system_id = factor(system_id, levels = c("WT_TMP", "WT_4DTMP", "L28R_TMP", "L28R_4DTMP")))

# Figure 1: D evaluated at each distinct computational level.
#
# This figure previously drew a single bar with a bootstrap 95% CI. That
# interval has been withdrawn: it resampled duplicate result files as if they
# were replicates (see docs/LIMITATIONS.md). There are no replicates at a fixed
# level, so each level is now shown as its own point and the uncertainty shown
# is the spread between them.
levels_tbl <- read_csv(file.path(root, "results", "tables", "endpoint_by_level.csv"), show_col_types = FALSE) %>%
  filter(complete) %>%
  mutate(
    level_label = sprintf("%s / %s / %s", method, basis, ifelse(nadph_embedding, "embed", "no embed")),
    level_label = factor(level_label, levels = level_label[order(D_hartree)]),
    is_primary = role == "primary_pilot"
  )

range_lo <- endpoint_json$range_hartree[[1]]
range_hi <- endpoint_json$range_hartree[[2]]

p1 <- ggplot(levels_tbl, aes(x = level_label, y = D_hartree)) +
  annotate("rect", xmin = -Inf, xmax = Inf, ymin = range_lo, ymax = range_hi, fill = "#2563eb", alpha = 0.10) +
  geom_hline(yintercept = 0, linetype = "dashed", color = "#111827") +
  geom_segment(aes(xend = level_label, y = 0, yend = D_hartree), color = "#94a3b8", linewidth = 0.5) +
  geom_point(aes(shape = is_primary), color = "#2563eb", size = 3.6) +
  scale_shape_manual(values = c("TRUE" = 17, "FALSE" = 16), labels = c("TRUE" = "primary pilot", "FALSE" = "sensitivity"), name = NULL) +
  coord_flip(ylim = c(min(range_lo, -0.02) - 0.01, max(0.005, range_hi + 0.01))) +
  labs(
    title = "Difference-in-differences endpoint D, by computational level",
    subtitle = sprintf("Negative at all %d levels; shaded band is the spread (%.4f Ha), not a confidence interval", nrow(levels_tbl), endpoint_json$spread_hartree),
    x = "",
    y = expression("D (Hartree)"),
    caption = "No replicates exist at a fixed level; see docs/LIMITATIONS.md"
  ) +
  theme_minimal(base_size = 13) +
  theme(plot.title = element_text(face = "bold"), plot.subtitle = element_text(color = "#334155"), legend.position = "bottom")

# Figure 2: energy comparison by system
p2 <- ggplot(system_summary, aes(x = system_id, y = mean_energy, fill = system_id)) +
  geom_col(width = 0.8, color = "#0f172a", linewidth = 0.35) +
  scale_fill_manual(values = c(
    "WT_TMP" = "#4C78A8",
    "WT_4DTMP" = "#F58518",
    "L28R_TMP" = "#54A24B",
    "L28R_4DTMP" = "#B279A2"
  )) +
  labs(
    title = "Classical HF interaction energies by system",
    subtitle = "More negative values indicate stronger stabilization",
    x = "System",
    y = expression("Interaction energy (Hartree)"),
    caption = "Values were derived from the repo's counterpoise-corrected classical outputs"
  ) +
  theme_minimal(base_size = 13) +
  theme(legend.position = "none", plot.title = element_text(face = "bold"), plot.subtitle = element_text(color = "#334155"))

# Figure 3: robustness/uncertainty summary using sensitivity rows from classical_contrasts.csv
contrast_sensitivity <- read_csv(file.path(root, "results", "tables", "classical_contrasts.csv"), show_col_types = FALSE)
contrast_sensitivity <- contrast_sensitivity %>%
  mutate(label = paste(method, basis, if_else(nadph_embedding, "embed", "noembed"), sep = " / "))

p3 <- ggplot(contrast_sensitivity, aes(x = factor(status, levels = c("pilot_only", "sensitivity")), y = D_hartree, fill = factor(status))) +
  geom_boxplot(width = 0.6, outlier.shape = 21) +
  geom_jitter(width = 0.08, size = 2.2, alpha = 0.8, color = "#111827") +
  scale_fill_manual(values = c("pilot_only" = "#2563eb", "sensitivity" = "#f59e0b")) +
  labs(
    title = "Robustness of the D contrast across sensitivity checks",
    subtitle = "The observed contrast remains negative across the documented sensitivity rows",
    x = "Status",
    y = expression("D (Hartree)"),
    caption = "Sensitivity rows from results/tables/classical_contrasts.csv"
  ) +
  theme_minimal(base_size = 13) +
  theme(legend.position = "none", plot.title = element_text(face = "bold"), plot.subtitle = element_text(color = "#334155"))

# Combine and save
fig <- plot_grid(p1, p2, p3, ncol = 1, rel_heights = c(1, 1, 1))

# Save high-resolution PNG and PDF
ggsave(file.path(fig_dir, "publication_summary.png"), fig, width = 10, height = 11, dpi = 300, bg = "white")
ggsave(file.path(fig_dir, "publication_summary.pdf"), fig, width = 10, height = 11, device = cairo_pdf)

# Save the individual plots too
for (i in seq_along(list(p1, p2, p3))) {
  ggsave(file.path(fig_dir, sprintf("figure_%d.png", i)), get(paste0("p", i)), width = 8, height = 5, dpi = 300, bg = "white")
  ggsave(file.path(fig_dir, sprintf("figure_%d.pdf", i)), get(paste0("p", i)), width = 8, height = 5, device = cairo_pdf)
}

cat("Saved figures to", fig_dir, "\n")
