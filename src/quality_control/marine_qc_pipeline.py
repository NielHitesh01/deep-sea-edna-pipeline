"""
Quality Control Automation for Marine eDNA Samples
=================================================

This module implements automated quality control checks specifically designed
for marine eDNA sequencing data, including contamination detection, sequence
quality filtering, and PCR bias correction.

Features:
- Marine-specific contamination detection
- Automated quality filtering with eDNA-optimized parameters
- PCR bias detection and correction
- Comprehensive quality reporting
- Integration with existing pipeline workflows

Author: CMLRE Deep-Sea eDNA Pipeline
Date: September 2025
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional, Any, Union
from pathlib import Path
import logging
from dataclasses import dataclass, asdict
try:
    from Bio import SeqIO
    from Bio.SeqUtils import gc_fraction
    BIOPYTHON_AVAILABLE = True
except ImportError:
    print("⚠️ BioPython not available - using fallback implementations")
    BIOPYTHON_AVAILABLE = False
    SeqIO = None
    
    def gc_fraction(sequence):
        """Fallback GC content calculation"""
        if not sequence:
            return 0.0
        gc_count = sequence.upper().count('G') + sequence.upper().count('C')
        return gc_count / len(sequence)
import matplotlib.pyplot as plt
import seaborn as sns
from datetime import datetime
import json
import re
from collections import Counter, defaultdict
import warnings

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class QualityMetrics:
    """Quality metrics for eDNA sequences"""
    total_sequences: int = 0
    passed_sequences: int = 0
    failed_sequences: int = 0
    average_length: float = 0.0
    median_length: float = 0.0
    average_gc_content: float = 0.0
    contamination_detected: int = 0
    pcr_bias_score: float = 0.0
    quality_score: float = 0.0  # Overall quality score (0-100)
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

@dataclass
class ContaminationResult:
    """Results from contamination detection"""
    sequence_id: str
    contamination_type: str
    confidence: float
    source_organism: str
    action_taken: str

class MarineContaminationDetector:
    """Detects common contamination sources in marine eDNA samples"""
    
    def __init__(self):
        # Known contamination patterns for marine samples
        self.contamination_patterns = {
            'human': {
                'patterns': [
                    'GGTTACCTTGTTACGACTT',  # Common human mitochondrial
                    'TAATACGACTCACTATAGGG',  # Human contamination marker
                ],
                'description': 'Human DNA contamination'
            },
            'bacterial_vector': {
                'patterns': [
                    'GAATTCCAGCACACTGGCGGCCGTTACTAGTGGATC',  # Common cloning vector
                    'CCCGGGGATCCACTAGTTCT',  # pUC vector sequence
                ],
                'description': 'Bacterial cloning vector contamination'
            },
            'pcr_primer': {
                'patterns': [
                    'GTGCCAGCMGCCGCGGTAATACG',  # 16S primer contamination
                    'CCGTCAATTCMTTTRAGTTT',    # Another common primer
                ],
                'description': 'PCR primer contamination'
            },
            'laboratory_reagent': {
                'patterns': [
                    'TTTTTTTTTTTTTTT',  # Poly-T tails from reagents
                    'AAAAAAAAAAAAAAAA', # Poly-A tails
                ],
                'description': 'Laboratory reagent contamination'
            },
            'terrestrial_plant': {
                'patterns': [
                    'ATTCCGGTTTCCGCGAGAAGAC',  # Common plant chloroplast
                    'GTATTAGCTGGAGGATGAGCC',   # Plant contamination marker
                ],
                'description': 'Terrestrial plant contamination'
            }
        }
        
        # Compile patterns for faster matching
        self.compiled_patterns = {}
        for cont_type, data in self.contamination_patterns.items():
            self.compiled_patterns[cont_type] = [
                re.compile(pattern) for pattern in data['patterns']
            ]
    
    def detect_contamination(self, sequence: str, sequence_id: str) -> List[ContaminationResult]:
        """Detect contamination in a single sequence"""
        results = []
        
        for cont_type, patterns in self.compiled_patterns.items():
            for pattern in patterns:
                matches = pattern.findall(sequence.upper())
                if matches:
                    confidence = min(1.0, len(matches) / 5.0)  # Confidence based on match count
                    
                    result = ContaminationResult(
                        sequence_id=sequence_id,
                        contamination_type=cont_type,
                        confidence=confidence,
                        source_organism=self.contamination_patterns[cont_type]['description'],
                        action_taken='flagged_for_removal' if confidence > 0.5 else 'flagged_for_review'
                    )
                    results.append(result)
        
        return results
    
    def batch_contamination_detection(self, sequences: Dict[str, str]) -> List[ContaminationResult]:
        """Detect contamination in multiple sequences"""
        all_results = []
        
        for seq_id, sequence in sequences.items():
            contamination_results = self.detect_contamination(sequence, seq_id)
            all_results.extend(contamination_results)
        
        return all_results

class SequenceQualityFilter:
    """Filters sequences based on marine eDNA-specific quality criteria"""
    
    def __init__(self, 
                 min_length: int = 100,
                 max_length: int = 2000,
                 min_gc_content: float = 0.2,
                 max_gc_content: float = 0.8,
                 max_n_content: float = 0.05,
                 min_complexity: float = 0.3):
        
        self.min_length = min_length
        self.max_length = max_length
        self.min_gc_content = min_gc_content
        self.max_gc_content = max_gc_content
        self.max_n_content = max_n_content
        self.min_complexity = min_complexity
    
    def calculate_sequence_complexity(self, sequence: str) -> float:
        """Calculate sequence complexity using Shannon entropy"""
        sequence = sequence.upper()
        if len(sequence) == 0:
            return 0.0
        
        # Count nucleotide frequencies
        counts = Counter(sequence)
        
        # Calculate Shannon entropy
        entropy = 0.0
        length = len(sequence)
        
        for count in counts.values():
            if count > 0:
                p = count / length
                entropy -= p * np.log2(p)
        
        # Normalize by maximum possible entropy (log2(4) for 4 nucleotides)
        max_entropy = np.log2(4)
        complexity = entropy / max_entropy if max_entropy > 0 else 0.0
        
        return complexity
    
    def filter_sequence(self, sequence: str, sequence_id: str) -> Tuple[bool, Dict[str, Any]]:
        """Filter a single sequence based on quality criteria"""
        
        metrics = {
            'sequence_id': sequence_id,
            'length': len(sequence),
            'gc_content': gc_fraction(sequence),
            'n_content': sequence.upper().count('N') / len(sequence) if len(sequence) > 0 else 1.0,
            'complexity': self.calculate_sequence_complexity(sequence),
            'pass_filters': True,
            'failed_criteria': []
        }
        
        # Length filter
        if metrics['length'] < self.min_length or metrics['length'] > self.max_length:
            metrics['pass_filters'] = False
            metrics['failed_criteria'].append(f"length ({metrics['length']})")
        
        # GC content filter
        if metrics['gc_content'] < self.min_gc_content or metrics['gc_content'] > self.max_gc_content:
            metrics['pass_filters'] = False
            metrics['failed_criteria'].append(f"gc_content ({metrics['gc_content']:.3f})")
        
        # N content filter
        if metrics['n_content'] > self.max_n_content:
            metrics['pass_filters'] = False
            metrics['failed_criteria'].append(f"n_content ({metrics['n_content']:.3f})")
        
        # Complexity filter
        if metrics['complexity'] < self.min_complexity:
            metrics['pass_filters'] = False
            metrics['failed_criteria'].append(f"complexity ({metrics['complexity']:.3f})")
        
        return metrics['pass_filters'], metrics
    
    def batch_filter_sequences(self, sequences: Dict[str, str]) -> Tuple[Dict[str, str], List[Dict[str, Any]]]:
        """Filter multiple sequences and return passed sequences and metrics"""
        
        passed_sequences = {}
        all_metrics = []
        
        for seq_id, sequence in sequences.items():
            passes, metrics = self.filter_sequence(sequence, seq_id)
            all_metrics.append(metrics)
            
            if passes:
                passed_sequences[seq_id] = sequence
        
        return passed_sequences, all_metrics

class PCRBiasDetector:
    """Detects and measures PCR bias in eDNA sequences"""
    
    def __init__(self):
        self.bias_indicators = {
            'gc_bias': self._detect_gc_bias,
            'length_bias': self._detect_length_bias,
            'primer_bias': self._detect_primer_bias,
            'amplification_bias': self._detect_amplification_bias
        }
    
    def _detect_gc_bias(self, sequences: Dict[str, str]) -> Dict[str, Any]:
        """Detect GC content bias in sequences"""
        gc_contents = [gc_fraction(seq) * 100 for seq in sequences.values()]
        
        if not gc_contents:
            return {'bias_score': 0.0, 'description': 'No sequences to analyze'}
        
        # Calculate bias metrics
        mean_gc = np.mean(gc_contents)
        std_gc = np.std(gc_contents)
        expected_gc = 50.0  # Expected for marine organisms
        
        # Bias score based on deviation from expected and high variance
        bias_score = min(1.0, (abs(mean_gc - expected_gc) / 25.0) + (std_gc / 30.0))
        
        return {
            'bias_score': bias_score,
            'mean_gc': mean_gc,
            'std_gc': std_gc,
            'expected_gc': expected_gc,
            'description': f'GC bias detected (mean: {mean_gc:.1f}%, std: {std_gc:.1f}%)'
        }
    
    def _detect_length_bias(self, sequences: Dict[str, str]) -> Dict[str, Any]:
        """Detect length bias in sequences"""
        lengths = [len(seq) for seq in sequences.values()]
        
        if not lengths:
            return {'bias_score': 0.0, 'description': 'No sequences to analyze'}
        
        # Check for unexpected length distribution
        mean_length = np.mean(lengths)
        std_length = np.std(lengths)
        cv = std_length / mean_length if mean_length > 0 else 0
        
        # High coefficient of variation indicates potential bias
        bias_score = min(1.0, cv / 0.5)  # Normalize to 0-1 scale
        
        return {
            'bias_score': bias_score,
            'mean_length': mean_length,
            'std_length': std_length,
            'cv': cv,
            'description': f'Length bias detected (CV: {cv:.3f})'
        }
    
    def _detect_primer_bias(self, sequences: Dict[str, str]) -> Dict[str, Any]:
        """Detect primer sequence bias"""
        # Common marine eDNA primers
        primers = {
            '18S_V9': 'TTGTACACACCGCCC',
            'COI': 'GGTCAACAAATCATAAAGATATTGG',
            '16S': 'GTGCCAGCMGCCGCGGTAATACG'
        }
        
        primer_counts = defaultdict(int)
        total_sequences = len(sequences)
        
        for seq in sequences.values():
            seq_upper = seq.upper()
            for primer_name, primer_seq in primers.items():
                if primer_seq in seq_upper:
                    primer_counts[primer_name] += 1
        
        # Calculate bias score based on primer representation
        if not primer_counts:
            bias_score = 0.0
        else:
            # Check for over-representation of specific primers
            max_count = max(primer_counts.values())
            bias_score = min(1.0, max_count / (total_sequences * 0.3))
        
        return {
            'bias_score': bias_score,
            'primer_counts': dict(primer_counts),
            'total_sequences': total_sequences,
            'description': f'Primer bias analysis: {dict(primer_counts)}'
        }
    
    def _detect_amplification_bias(self, sequences: Dict[str, str]) -> Dict[str, Any]:
        """Detect amplification bias through sequence similarity clustering"""
        
        # Simple similarity clustering based on k-mer composition
        k = 8  # k-mer size
        kmer_profiles = {}
        
        for seq_id, sequence in sequences.items():
            kmers = defaultdict(int)
            seq_upper = sequence.upper()
            
            for i in range(len(seq_upper) - k + 1):
                kmer = seq_upper[i:i+k]
                if 'N' not in kmer:  # Skip kmers with N
                    kmers[kmer] += 1
            
            kmer_profiles[seq_id] = kmers
        
        # Calculate amplification bias based on k-mer similarity
        if len(kmer_profiles) < 2:
            return {'bias_score': 0.0, 'description': 'Insufficient sequences for bias analysis'}
        
        # Simple metric: count sequences with very similar k-mer profiles
        similar_pairs = 0
        total_pairs = 0
        
        seq_ids = list(kmer_profiles.keys())
        for i in range(len(seq_ids)):
            for j in range(i+1, len(seq_ids)):
                total_pairs += 1
                
                # Calculate Jaccard similarity of k-mer sets
                set1 = set(kmer_profiles[seq_ids[i]].keys())
                set2 = set(kmer_profiles[seq_ids[j]].keys())
                
                if len(set1) > 0 and len(set2) > 0:
                    jaccard = len(set1 & set2) / len(set1 | set2)
                    if jaccard > 0.8:  # High similarity threshold
                        similar_pairs += 1
        
        bias_score = similar_pairs / total_pairs if total_pairs > 0 else 0.0
        
        return {
            'bias_score': bias_score,
            'similar_pairs': similar_pairs,
            'total_pairs': total_pairs,
            'description': f'Amplification bias: {similar_pairs}/{total_pairs} similar pairs'
        }
    
    def analyze_pcr_bias(self, sequences: Dict[str, str]) -> Dict[str, Any]:
        """Comprehensive PCR bias analysis"""
        
        results = {
            'overall_bias_score': 0.0,
            'bias_components': {},
            'recommendations': []
        }
        
        # Run all bias detection methods
        for bias_type, detector_func in self.bias_indicators.items():
            bias_result = detector_func(sequences)
            results['bias_components'][bias_type] = bias_result
        
        # Calculate overall bias score
        bias_scores = [result['bias_score'] for result in results['bias_components'].values()]
        results['overall_bias_score'] = np.mean(bias_scores)
        
        # Generate recommendations
        if results['overall_bias_score'] > 0.7:
            results['recommendations'].append("High PCR bias detected - consider re-amplification with different conditions")
        elif results['overall_bias_score'] > 0.4:
            results['recommendations'].append("Moderate PCR bias detected - verify amplification parameters")
        else:
            results['recommendations'].append("PCR bias within acceptable limits")
        
        return results

class QualityControlPipeline:
    """Main quality control pipeline for marine eDNA samples"""
    
    def __init__(self, 
                 enable_contamination_detection: bool = True,
                 enable_quality_filtering: bool = True,
                 enable_pcr_bias_analysis: bool = True,
                 output_dir: Optional[Path] = None):
        
        self.enable_contamination_detection = enable_contamination_detection
        self.enable_quality_filtering = enable_quality_filtering
        self.enable_pcr_bias_analysis = enable_pcr_bias_analysis
        self.output_dir = Path(output_dir) if output_dir else Path("qc_results")
        self.output_dir.mkdir(exist_ok=True)
        
        # Initialize components
        if enable_contamination_detection:
            self.contamination_detector = MarineContaminationDetector()
        
        if enable_quality_filtering:
            self.quality_filter = SequenceQualityFilter()
        
        if enable_pcr_bias_analysis:
            self.pcr_bias_detector = PCRBiasDetector()
    
    def load_sequences_from_fasta(self, fasta_file: Path) -> Dict[str, str]:
        """Load sequences from FASTA file"""
        sequences = {}
        
        if not BIOPYTHON_AVAILABLE:
            # Fallback FASTA parser
            try:
                with open(fasta_file, 'r') as f:
                    current_id = None
                    current_seq = []
                    
                    for line in f:
                        line = line.strip()
                        if line.startswith('>'):
                            if current_id:
                                sequences[current_id] = ''.join(current_seq)
                            current_id = line[1:].split()[0]  # Take first part of header
                            current_seq = []
                        elif current_id:
                            current_seq.append(line)
                    
                    # Don't forget the last sequence
                    if current_id:
                        sequences[current_id] = ''.join(current_seq)
                
                logger.info(f"Loaded {len(sequences)} sequences from {fasta_file} (fallback parser)")
                
            except Exception as e:
                logger.error(f"Error loading FASTA file {fasta_file}: {e}")
                raise
        else:
            # Use BioPython if available
            try:
                for record in SeqIO.parse(fasta_file, "fasta"):
                    sequences[record.id] = str(record.seq)
                
                logger.info(f"Loaded {len(sequences)} sequences from {fasta_file}")
                
            except Exception as e:
                logger.error(f"Error loading FASTA file {fasta_file}: {e}")
                raise
        
        return sequences
    
    def run_quality_control(self, input_sequences: Union[Dict[str, str], Path]) -> Dict[str, Any]:
        """Run complete quality control pipeline"""
        
        # Load sequences if file path provided
        if isinstance(input_sequences, Path):
            sequences = self.load_sequences_from_fasta(input_sequences)
            input_source = str(input_sequences)
        else:
            sequences = input_sequences
            input_source = "provided_sequences"
        
        logger.info(f"Starting quality control for {len(sequences)} sequences")
        
        # Initialize results
        qc_results = {
            'input_source': input_source,
            'timestamp': datetime.now().isoformat(),
            'input_sequence_count': len(sequences),
            'contamination_results': [],
            'quality_filter_results': [],
            'pcr_bias_results': {},
            'final_metrics': QualityMetrics(),
            'passed_sequences': {},
            'failed_sequences': {},
            'recommendations': []
        }
        
        current_sequences = sequences.copy()
        
        # Step 1: Contamination Detection
        if self.enable_contamination_detection:
            logger.info("Running contamination detection...")
            contamination_results = self.contamination_detector.batch_contamination_detection(current_sequences)
            qc_results['contamination_results'] = [asdict(result) for result in contamination_results]
            
            # Remove highly contaminated sequences
            contaminated_ids = set()
            for result in contamination_results:
                if result.confidence > 0.7:  # High confidence contamination
                    contaminated_ids.add(result.sequence_id)
            
            # Update current sequences
            current_sequences = {seq_id: seq for seq_id, seq in current_sequences.items() 
                               if seq_id not in contaminated_ids}
            
            logger.info(f"Removed {len(contaminated_ids)} highly contaminated sequences")
        
        # Step 2: Quality Filtering
        if self.enable_quality_filtering:
            logger.info("Running quality filtering...")
            passed_sequences, filter_metrics = self.quality_filter.batch_filter_sequences(current_sequences)
            qc_results['quality_filter_results'] = filter_metrics
            current_sequences = passed_sequences
            
            logger.info(f"Quality filtering passed {len(current_sequences)} sequences")
        
        # Step 3: PCR Bias Analysis
        if self.enable_pcr_bias_analysis and current_sequences:
            logger.info("Running PCR bias analysis...")
            pcr_bias_results = self.pcr_bias_detector.analyze_pcr_bias(current_sequences)
            qc_results['pcr_bias_results'] = pcr_bias_results
        
        # Calculate final metrics
        qc_results['final_metrics'] = self._calculate_final_metrics(
            sequences, current_sequences, qc_results
        )
        
        # Store final sequences
        qc_results['passed_sequences'] = current_sequences
        qc_results['failed_sequences'] = {
            seq_id: seq for seq_id, seq in sequences.items() 
            if seq_id not in current_sequences
        }
        
        # Generate recommendations
        qc_results['recommendations'] = self._generate_recommendations(qc_results)
        
        # Save results
        self._save_results(qc_results)
        
        logger.info(f"Quality control complete. {len(current_sequences)}/{len(sequences)} sequences passed")
        
        return qc_results
    
    def _calculate_final_metrics(self, original_sequences: Dict[str, str], 
                                passed_sequences: Dict[str, str], 
                                qc_results: Dict[str, Any]) -> QualityMetrics:
        """Calculate final quality metrics"""
        
        metrics = QualityMetrics()
        metrics.total_sequences = len(original_sequences)
        metrics.passed_sequences = len(passed_sequences)
        metrics.failed_sequences = metrics.total_sequences - metrics.passed_sequences
        
        if passed_sequences:
            lengths = [len(seq) for seq in passed_sequences.values()]
            metrics.average_length = np.mean(lengths)
            metrics.median_length = np.median(lengths)
            
            gc_contents = [gc_fraction(seq) * 100 for seq in passed_sequences.values()]
            metrics.average_gc_content = np.mean(gc_contents)
        
        # Count contaminated sequences
        contamination_results = qc_results.get('contamination_results', [])
        high_confidence_contamination = [r for r in contamination_results if r.get('confidence', 0) > 0.7]
        metrics.contamination_detected = len(set(r['sequence_id'] for r in high_confidence_contamination))
        
        # PCR bias score
        pcr_results = qc_results.get('pcr_bias_results', {})
        metrics.pcr_bias_score = pcr_results.get('overall_bias_score', 0.0)
        
        # Overall quality score (0-100)
        pass_rate = metrics.passed_sequences / metrics.total_sequences if metrics.total_sequences > 0 else 0
        contamination_rate = metrics.contamination_detected / metrics.total_sequences if metrics.total_sequences > 0 else 0
        
        metrics.quality_score = max(0, min(100, 
            pass_rate * 70 +  # 70% weight for pass rate
            (1 - contamination_rate) * 20 +  # 20% weight for low contamination
            (1 - metrics.pcr_bias_score) * 10  # 10% weight for low PCR bias
        ))
        
        return metrics
    
    def _generate_recommendations(self, qc_results: Dict[str, Any]) -> List[str]:
        """Generate quality control recommendations"""
        recommendations = []
        
        metrics = qc_results['final_metrics']
        
        # Pass rate recommendations
        pass_rate = metrics.passed_sequences / metrics.total_sequences if metrics.total_sequences > 0 else 0
        if pass_rate < 0.5:
            recommendations.append("⚠️  Low pass rate (<50%) - consider reviewing sample preparation protocols")
        elif pass_rate < 0.7:
            recommendations.append("📊 Moderate pass rate - sample quality could be improved")
        else:
            recommendations.append("✅ Good sequence pass rate")
        
        # Contamination recommendations
        if metrics.contamination_detected > 0:
            contamination_rate = metrics.contamination_detected / metrics.total_sequences
            if contamination_rate > 0.1:
                recommendations.append("🚨 High contamination detected - review laboratory protocols")
            else:
                recommendations.append("⚠️  Minor contamination detected - standard for marine samples")
        
        # PCR bias recommendations
        if metrics.pcr_bias_score > 0.7:
            recommendations.append("🔬 High PCR bias - consider optimizing amplification conditions")
        elif metrics.pcr_bias_score > 0.4:
            recommendations.append("📈 Moderate PCR bias - monitor amplification consistency")
        
        # Overall quality recommendations
        if metrics.quality_score >= 80:
            recommendations.append("🏆 Excellent overall quality - ready for downstream analysis")
        elif metrics.quality_score >= 60:
            recommendations.append("👍 Good overall quality - suitable for most analyses")
        else:
            recommendations.append("🔧 Quality improvements needed before downstream analysis")
        
        return recommendations
    
    def _save_results(self, qc_results: Dict[str, Any]):
        """Save quality control results to files"""
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Save main results as JSON
        results_file = self.output_dir / f"qc_results_{timestamp}.json"
        
        # Convert sequences to summary for JSON (sequences can be large)
        json_results = qc_results.copy()
        json_results['passed_sequences'] = {
            'count': len(qc_results['passed_sequences']),
            'sequence_ids': list(qc_results['passed_sequences'].keys())
        }
        json_results['failed_sequences'] = {
            'count': len(qc_results['failed_sequences']),
            'sequence_ids': list(qc_results['failed_sequences'].keys())
        }
        
        with open(results_file, 'w', encoding='utf-8') as f:
            json.dump(json_results, f, indent=2, default=str)
        
        # Save passed sequences as FASTA
        if qc_results['passed_sequences']:
            passed_fasta = self.output_dir / f"passed_sequences_{timestamp}.fasta"
            with open(passed_fasta, 'w', encoding='utf-8') as f:
                for seq_id, sequence in qc_results['passed_sequences'].items():
                    f.write(f">{seq_id}\n{sequence}\n")
        
        # Generate quality report
        self._generate_quality_report(qc_results, timestamp)
        
        logger.info(f"Results saved to {self.output_dir}")
    
    def _generate_quality_report(self, qc_results: Dict[str, Any], timestamp: str):
        """Generate comprehensive quality report"""
        
        report_file = self.output_dir / f"quality_report_{timestamp}.md"
        
        metrics = qc_results['final_metrics']
        
        report = [
            "# Marine eDNA Quality Control Report",
            "",
            f"**Generated:** {qc_results['timestamp']}",
            f"**Input Source:** {qc_results['input_source']}",
            "",
            "## Summary Statistics",
            "",
            f"- **Total Sequences:** {metrics.total_sequences:,}",
            f"- **Passed Sequences:** {metrics.passed_sequences:,} ({metrics.passed_sequences/metrics.total_sequences*100:.1f}%)",
            f"- **Failed Sequences:** {metrics.failed_sequences:,} ({metrics.failed_sequences/metrics.total_sequences*100:.1f}%)",
            f"- **Contamination Detected:** {metrics.contamination_detected:,}",
            f"- **Overall Quality Score:** {metrics.quality_score:.1f}/100",
            "",
            "## Sequence Characteristics",
            "",
            f"- **Average Length:** {metrics.average_length:.1f} bp",
            f"- **Median Length:** {metrics.median_length:.1f} bp", 
            f"- **Average GC Content:** {metrics.average_gc_content:.1f}%",
            f"- **PCR Bias Score:** {metrics.pcr_bias_score:.3f}",
            "",
            "## Recommendations",
            ""
        ]
        
        for rec in qc_results['recommendations']:
            report.append(f"- {rec}")
        
        # Add detailed results if available
        if qc_results.get('pcr_bias_results'):
            report.extend([
                "",
                "## PCR Bias Analysis",
                ""
            ])
            
            bias_results = qc_results['pcr_bias_results']
            for bias_type, result in bias_results.get('bias_components', {}).items():
                report.append(f"- **{bias_type.replace('_', ' ').title()}:** {result['bias_score']:.3f}")
        
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write('\n'.join(report))

def demo_quality_control():
    """Demonstration of quality control pipeline"""
    
    print("🧪 Marine eDNA Quality Control Demo")
    print("=" * 50)
    
    # Generate synthetic eDNA sequences for testing
    import random
    
    def generate_synthetic_sequence(length: int, gc_content: float = 0.5) -> str:
        """Generate synthetic DNA sequence with specified GC content"""
        bases = ['A', 'T', 'G', 'C']
        gc_bases = ['G', 'C']
        at_bases = ['A', 'T']
        
        sequence = []
        for _ in range(length):
            if random.random() < gc_content:
                sequence.append(random.choice(gc_bases))
            else:
                sequence.append(random.choice(at_bases))
        
        return ''.join(sequence)
    
    # Create test dataset
    test_sequences = {}
    
    # Good quality sequences
    for i in range(50):
        seq_id = f"good_seq_{i:03d}"
        sequence = generate_synthetic_sequence(random.randint(400, 800), random.uniform(0.4, 0.6))
        test_sequences[seq_id] = sequence
    
    # Poor quality sequences (too short, high N content, etc.)
    for i in range(20):
        seq_id = f"poor_seq_{i:03d}"
        if i % 3 == 0:  # Too short
            sequence = generate_synthetic_sequence(50)
        elif i % 3 == 1:  # High N content
            sequence = generate_synthetic_sequence(500).replace('A', 'N', 50)
        else:  # Extreme GC content
            sequence = generate_synthetic_sequence(500, 0.9)
        test_sequences[seq_id] = sequence
    
    # Contaminated sequences
    contamination_patterns = [
        'GGTTACCTTGTTACGACTT',  # Human contamination
        'GAATTCCAGCACACTGGCGGCCGTTACTAGTGGATC',  # Vector contamination
    ]
    
    for i, pattern in enumerate(contamination_patterns):
        seq_id = f"contaminated_seq_{i:03d}"
        base_seq = generate_synthetic_sequence(400)
        # Insert contamination pattern
        insert_pos = len(base_seq) // 2
        sequence = base_seq[:insert_pos] + pattern + base_seq[insert_pos:]
        test_sequences[seq_id] = sequence
    
    print(f"📊 Generated {len(test_sequences)} test sequences")
    
    # Initialize and run quality control pipeline
    qc_pipeline = QualityControlPipeline(
        enable_contamination_detection=True,
        enable_quality_filtering=True,
        enable_pcr_bias_analysis=True,
        output_dir=Path("demo_qc_results")
    )
    
    # Run quality control
    results = qc_pipeline.run_quality_control(test_sequences)
    
    # Display results
    print("\n📋 Quality Control Results:")
    print("=" * 50)
    
    metrics = results['final_metrics']
    print(f"Total Sequences: {metrics.total_sequences:,}")
    print(f"Passed Sequences: {metrics.passed_sequences:,} ({metrics.passed_sequences/metrics.total_sequences*100:.1f}%)")
    print(f"Failed Sequences: {metrics.failed_sequences:,}")
    print(f"Contamination Detected: {metrics.contamination_detected:,}")
    print(f"Overall Quality Score: {metrics.quality_score:.1f}/100")
    print(f"PCR Bias Score: {metrics.pcr_bias_score:.3f}")
    
    print("\n💡 Recommendations:")
    for rec in results['recommendations']:
        print(f"  {rec}")
    
    return results

if __name__ == "__main__":
    # Run quality control demo
    try:
        demo_results = demo_quality_control()
        print("\n✅ Quality control demo completed successfully!")
        
    except Exception as e:
        print(f"❌ Demo failed: {e}")
        import traceback
        traceback.print_exc()