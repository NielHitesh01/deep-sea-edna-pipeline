"""
Dataset configurations for the Deep-Sea eDNA Pipeline
"""

PRESET_DATASETS = {
    "Marine_16S": {
        "name": "Marine 16S rRNA",
        "description": "Standard marine bacterial 16S rRNA analysis pipeline",
        "config": {
            "primer_forward": "GTGYCAGCMGCCGCGGTAA",
            "primer_reverse": "GGACTACNVGGGTWTCTAAT",
            "min_length": 250,
            "max_length": 400,
            "min_quality": 25,
            "clustering_threshold": 0.97
        }
    },
    "Fungal_ITS": {
        "name": "Fungal ITS",
        "description": "Internal Transcribed Spacer analysis for marine fungi",
        "config": {
            "primer_forward": "GCATCGATGAAGAACGCAGC",
            "primer_reverse": "TCCTCCGCTTATTGATATGC",
            "min_length": 200,
            "max_length": 500,
            "min_quality": 20,
            "clustering_threshold": 0.95
        }
    },
    "Marine_18S": {
        "name": "Marine Eukaryotic 18S",
        "description": "Marine eukaryotic diversity analysis using 18S rRNA",
        "config": {
            "primer_forward": "CCAGCASCYGCGGTAATTCC",
            "primer_reverse": "ACTTTCGTTCTTGATYRA",
            "min_length": 300,
            "max_length": 500,
            "min_quality": 25,
            "clustering_threshold": 0.97
        }
    },
    "Deep_Sea_Viral": {
        "name": "Deep Sea Viral",
        "description": "Deep sea viral diversity analysis",
        "config": {
            "primer_forward": "GARGGIGCIACIGTIYTIGAYGC",
            "primer_reverse": "GCIGCRTTIARRTTICCRTG",
            "min_length": 150,
            "max_length": 300,
            "min_quality": 20,
            "clustering_threshold": 0.90
        }
    }
}