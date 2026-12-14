# Does the CIO risk rating at project start predict a cost overrun? (R version)
# Same data, same specification as notebooks/02_logit_python.py, so the two can be compared
# line by line. Base R glm() for the model; sandwich + lmtest for standard errors clustered
# by investment (projects under one investment share a rating and a team).
#
# install.packages(c("duckdb", "DBI", "sandwich", "lmtest"))

suppressPackageStartupMessages({ library(sandwich); library(lmtest) })

csv <- Sys.getenv("FCT_CSV")   # optional: read an exported CSV instead of the DuckDB file
df <- if (nzchar(csv)) read.csv(csv, colClasses = c(agency_code = "character")) else {
  con <- DBI::dbConnect(duckdb::duckdb(), "data/federal_it_risk.duckdb", read_only = TRUE)
  on.exit(DBI::dbDisconnect(con, shutdown = TRUE))
  DBI::dbGetQuery(con, "select * from fct_project_outcome")
}

df <- subset(df, planned_cost_m > 0 & !is.na(duration_days))
df$y_cost10  <- as.integer(as.logical(df$cost_overrun_10))
df$y_sched10 <- as.integer(as.logical(df$schedule_slip_10))
df$log_cost  <- log(df$planned_cost_m)
df$log_dur   <- log1p(pmax(df$duration_days, 0))
df$software  <- as.integer(as.logical(ifelse(is.na(df$is_software_project), FALSE, df$is_software_project)))
df$rated_low <- as.integer(df$cio_score_at_start >= 4)   # 4-5 = low risk vs 1-3

# Same agency pooling rule as Python: < 20 projects or no events of either kind -> "Other".
g <- aggregate(cbind(n = 1, c = y_cost10, s = y_sched10) ~ agency_code, data = df, FUN = sum)
keep <- g$agency_code[g$n >= 20 & g$c > 0 & g$s > 0]
df$agency <- factor(ifelse(df$agency_code %in% keep, df$agency_code, "Other"))
df$agency <- relevel(df$agency, ref = sort(levels(df$agency))[1])

cat(sprintf("n = %d projects, %d investments\n", nrow(df), length(unique(df$investment_uii))))

auc <- function(y, p) {           # rank-based AUC, no extra package needed
  r <- rank(p); n1 <- sum(y == 1); n0 <- sum(y == 0)
  (sum(r[y == 1]) - n1 * (n1 + 1) / 2) / (n1 * n0)
}

out <- list()
for (y in c("y_cost10", "y_sched10")) {
  f0 <- as.formula(paste(y, "~ rated_low"))
  f1 <- as.formula(paste(y, "~ rated_low + log_cost + log_dur + software + agency"))
  fs <- as.formula(paste(y, "~ cio_score_at_start + log_cost + log_dur + software + agency"))
  m0 <- glm(f0, family = binomial, data = df)
  m1 <- glm(f1, family = binomial, data = df)
  ms <- glm(fs, family = binomial, data = df)
  ct  <- coeftest(m1, vcov = vcovCL(m1, cluster = ~investment_uii, type = "HC0"))
  ct0 <- coeftest(m0, vcov = vcovCL(m0, cluster = ~investment_uii, type = "HC0"))
  cts <- coeftest(ms, vcov = vcovCL(ms, cluster = ~investment_uii, type = "HC0"))
  b <- ct["rated_low", ]; ci <- exp(b[1] + c(-1, 1) * qnorm(.975) * b[2])
  cat(sprintf("\n=== %s ===\n", y)); print(round(ct[!grepl("^agency", rownames(ct)), ], 3))
  cat(sprintf("Odds ratio, rated low vs medium/high: %.2f (95%% CI %.2f-%.2f), p=%.3f\n",
              exp(b[1]), ci[1], ci[2], b[4]))
  out[[y]] <- data.frame(outcome = y, n = nrow(df), or_rated_low = exp(b[1]),
    ci_lo = ci[1], ci_hi = ci[2], p_rated_low = b[4],
    or_rated_low_unadjusted = exp(ct0["rated_low", 1]), p_unadjusted = ct0["rated_low", 4],
    score_or = exp(cts["cio_score_at_start", 1]), score_p = cts["cio_score_at_start", 4],
    auc_rating = auc(df[[y]], fitted(m0)), auc_full = auc(df[[y]], fitted(m1)))
}
res <- do.call(rbind, out)
print(round(res[, -1], 3))
write.csv(res, "outputs/model_results_r.csv", row.names = FALSE)
