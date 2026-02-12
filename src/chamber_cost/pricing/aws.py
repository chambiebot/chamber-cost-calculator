"""AWS EC2 GPU instance pricing data.

Prices are per hour in USD for us-east-1 region as of Feb 2026.
Source: AWS EC2 pricing page
"""

AWS_PRICING = {
    "A100": {
        "instance_type": "p4d.24xlarge",
        "gpus_per_instance": 8,
        "gpu_memory": "40GB",
        "on_demand": 32.77,  # per hour
        "reserved_1yr": 19.66,  # per hour (no upfront, 1-year)
        "reserved_3yr": 13.11,  # per hour (no upfront, 3-year)
        "spot_avg": 9.83,  # per hour (average spot price)
        "spot_range": [6.55, 16.39],  # [min, max] spot price range
    },
    "H100": {
        "instance_type": "p5.48xlarge",
        "gpus_per_instance": 8,
        "gpu_memory": "80GB",
        "on_demand": 98.32,  # per hour
        "reserved_1yr": 58.99,  # per hour (no upfront, 1-year)
        "reserved_3yr": 39.33,  # per hour (no upfront, 3-year)
        "spot_avg": 29.50,  # per hour (average spot price)
        "spot_range": [19.66, 49.16],  # [min, max] spot price range
    },
    "H200": {
        "instance_type": "p5e.48xlarge",
        "gpus_per_instance": 8,
        "gpu_memory": "141GB",
        "on_demand": 130.56,  # per hour (estimated, new instance type)
        "reserved_1yr": 78.34,  # per hour (no upfront, 1-year)
        "reserved_3yr": 52.22,  # per hour (no upfront, 3-year)
        "spot_avg": 39.17,  # per hour (average spot price)
        "spot_range": [26.11, 65.28],  # [min, max] spot price range
    },
    "B200": {
        "instance_type": "p6.48xlarge",
        "gpus_per_instance": 8,
        "gpu_memory": "192GB",
        "on_demand": 180.00,  # per hour (estimated, upcoming)
        "reserved_1yr": 108.00,  # per hour (no upfront, 1-year, estimated)
        "reserved_3yr": 72.00,  # per hour (no upfront, 3-year, estimated)
        "spot_avg": 54.00,  # per hour (average spot price, estimated)
        "spot_range": [36.00, 90.00],  # [min, max] spot price range
    },
}

# Regional multipliers (us-east-1 is baseline 1.0)
AWS_REGIONAL_MULTIPLIERS = {
    "us-east-1": 1.0,
    "us-east-2": 1.0,
    "us-west-1": 1.1,
    "us-west-2": 1.05,
    "eu-west-1": 1.12,
    "eu-central-1": 1.15,
    "ap-southeast-1": 1.18,
    "ap-northeast-1": 1.2,
}
