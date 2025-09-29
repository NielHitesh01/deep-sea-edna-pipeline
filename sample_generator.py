from src.data_preprocessing.sample_generator import DeepSeaSequenceGenerator

generator = DeepSeaSequenceGenerator()
generator.generate_fastq("path/to/output.fastq.gz", num_reads=10000)
generator.generate_fasta("path/to/reference.fasta.gz", num_sequences=1000)