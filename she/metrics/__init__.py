"""SHE metrics helpers — durable Actions timing and agent throughput reducers.

No network. No dependency on the deprecated /timing endpoint.
"""

from she.metrics.agent_throughput import ThroughputMetrics, reduce_events
from she.metrics.model_fit_projection import project_model_fit_view
from she.metrics.model_fit import (
    CalibrationMetrics,
    ModelFitUncertainty,
    block_bootstrap_mean_nll,
    build_model_fit_record,
    ModelFitMetrics,
    calibration_metrics,
    brier_score,
    comparability_group,
    comparability_groups,
    expected_calibration_error,
    predictive_fit,
)
from she.metrics.job_timestamps import (
    DEFAULT_FAILURE_CONCLUSIONS,
    JobDuration,
    RunJobStats,
    WorkflowWindowStats,
    aggregate_run_job_stats,
    aggregate_workflow_window,
    duration_ms_from_job,
    duration_ms_from_jobs,
    parse_iso_ms,
    queue_ms_from_job,
)

__all__ = [
    "DEFAULT_FAILURE_CONCLUSIONS",
    "JobDuration",
    "CalibrationMetrics",
    "ModelFitUncertainty",
    "block_bootstrap_mean_nll",
    "build_model_fit_record",
    "ModelFitMetrics",
    "calibration_metrics",
    "RunJobStats",
    "ThroughputMetrics",
    "WorkflowWindowStats",
    "aggregate_run_job_stats",
    "aggregate_workflow_window",
    "brier_score",
    "comparability_group",
    "comparability_groups",
    "duration_ms_from_job",
    "duration_ms_from_jobs",
    "expected_calibration_error",
    "parse_iso_ms",
    "predictive_fit",
    "project_model_fit_view",
    "queue_ms_from_job",
    "reduce_events",
]

from she.metrics.agent_throughput import ThroughputMetrics, reduce_events
from she.metrics.tdqs import TDQS_SPEC_VERSION, context_signals, overall_server_score, weighted_score
