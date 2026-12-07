-- Reference only. Not executed in Databricks.
-- Grant SELECT only on the approved view. Supply region through a bound parameter.
SELECT period,
       SUM(scheduled) AS scheduled,
       SUM(on_time) AS on_time,
       ROUND(100.0 * SUM(on_time) / NULLIF(SUM(scheduled), 0), 2) AS otp
FROM sandbox.reliability.service_metrics
WHERE (:region = 'All' OR region = :region)
GROUP BY period
ORDER BY period;
