"""GCP Compute Engine GPU instance pricing data.

Prices are per hour in USD for us-central1 region as of Feb 2026.
Source: GCP pricing calculator and documentation
"""

GCP_PRICING = {
    "A100": {
        "instance_type": "a2-ultragpu-8g",
        "gpus_per_instance": 8,
        "gpu_memory": "40GB",
        "on_demand": 31.22,  # per hour
        "reserved_1yr": 21.85,  # per hour (1-year commitment)
        "reserved_3yr": 15.61,  # per hour (3-year commitment)
        "spot_avg": 9.37,  # per hour (preemptible)
        "spot_range": [9.37, 12.49],  # relatively stable for preemptible
    },
    "H100": {
        "instance_type": "a3-highgpu-8g",
        "gpus_per_instance": 8,
        "gpu_memory": "80GB",
        "on_demand": 93.60,  # per hour
        "reserved_1yr": 65.52,  # per hour (1-year commitment)
        "reserved_3yr": 46.80,  # per hour (3-year commitment)
        "spot_avg": 28.08,  # per hour (preemptible)
        "spot_range": [28.08, 37.44],  # relatively stable for preemptible
    },
    "H200": {
        "instance_type": "a3-megagpu-8g",
        "gpus_per_instance": 8,
        "gpu_memory": "141GB",
        "on_demand": 124.80,  # per hour (estimated)
        "reserved_1yr": 87.36,  # per hour (1-year commitment)
        "reserved_3yr": 62.40,  # per hour (3-year commitment)
        "spot_avg": 37.44,  # per hour (preemptible)
        "spot_range": [37.44, 49.92],  # relatively stable for preemptible
    },
    "B200": {
        "instance_type": "a4-ultragpu-8g",
        "gpus_per_instance": 8,
        "gpu_memory": "192GB",
        "on_demand": 172.00,  # per hour (estimated, upcoming)
        "reserved_1yr": 120.40,  # per hour (1-year commitment, estimated)
        "reserved_3yr": 86.00,  # per hour (3-year commitment, estimated)
        "spot_avg": 51.60,  # per hour (preemptible, estimated)
        "spot_range": [51.60, 68.80],  # relatively stable for preemptible
    },
}

# Regional multipliers (us-central1 is baseline 1.0)
GCP_REGIONAL_MULTIPLIERS = {
    "us-central1": 1.0,
    "us-east1": 1.0,
    "us-west1": 1.05,
    "us-west4": 1.08,
    "europe-west1": 1.12,
    "europe-west4": 1.1,
    "asia-southeast1": 1.16,
    "asia-northeast1": 1.18,
}
