"""Azure Virtual Machines GPU instance pricing data.

Prices are per hour in USD for East US region as of Feb 2026.
Source: Azure pricing calculator
"""

AZURE_PRICING = {
    "A100": {
        "instance_type": "Standard_ND96asr_v4",
        "gpus_per_instance": 8,
        "gpu_memory": "40GB",
        "on_demand": 32.77,  # per hour
        "reserved_1yr": 21.81,  # per hour (1-year reserved)
        "reserved_3yr": 16.39,  # per hour (3-year reserved)
        "spot_avg": 10.50,  # per hour (spot, average)
        "spot_range": [6.55, 19.66],  # wider variance on Azure spot
    },
    "H100": {
        "instance_type": "Standard_ND96isr_H100_v5",
        "gpus_per_instance": 8,
        "gpu_memory": "80GB",
        "on_demand": 99.60,  # per hour
        "reserved_1yr": 66.36,  # per hour (1-year reserved)
        "reserved_3yr": 49.80,  # per hour (3-year reserved)
        "spot_avg": 31.87,  # per hour (spot, average)
        "spot_range": [19.92, 59.76],  # wider variance on Azure spot
    },
    "H200": {
        "instance_type": "Standard_ND96isr_H200_v5",
        "gpus_per_instance": 8,
        "gpu_memory": "141GB",
        "on_demand": 132.48,  # per hour (estimated)
        "reserved_1yr": 88.19,  # per hour (1-year reserved)
        "reserved_3yr": 66.24,  # per hour (3-year reserved)
        "spot_avg": 42.39,  # per hour (spot, average)
        "spot_range": [26.50, 79.49],  # wider variance on Azure spot
    },
    "B200": {
        "instance_type": "Standard_ND96isr_B200_v6",
        "gpus_per_instance": 8,
        "gpu_memory": "192GB",
        "on_demand": 185.00,  # per hour (estimated, upcoming)
        "reserved_1yr": 123.20,  # per hour (1-year reserved, estimated)
        "reserved_3yr": 92.50,  # per hour (3-year reserved, estimated)
        "spot_avg": 59.20,  # per hour (spot, average, estimated)
        "spot_range": [37.00, 111.00],  # wider variance on Azure spot
    },
}

# Regional multipliers (East US is baseline 1.0)
AZURE_REGIONAL_MULTIPLIERS = {
    "eastus": 1.0,
    "eastus2": 1.0,
    "westus": 1.08,
    "westus2": 1.05,
    "northeurope": 1.1,
    "westeurope": 1.12,
    "southeastasia": 1.15,
    "japaneast": 1.18,
}
