"""
Taxonomic Hierarchy Management for Marine eDNA Analysis
======================================================

This module provides specialized taxonomic hierarchy management for marine
organisms, including NCBI taxonomy integration, phylogenetic tree construction,
and marine-specific taxonomic validation.

Features:
- NCBI Taxonomy database integration
- Phylogenetic tree construction and validation
- Marine organism taxonomic validation
- Lineage completion and correction
- Taxonomic consensus algorithms
- Evolutionary distance calculations

Author: CMLRE Deep-Sea eDNA Pipeline
Date: September 2025
"""

import logging
import sqlite3
from typing import Dict, List, Optional, Tuple, Set, Any
from dataclasses import dataclass, field
from pathlib import Path
import json
import requests
from urllib.parse import quote
import time
from collections import defaultdict, deque, Counter
import networkx as nx
from datetime import datetime
import pickle
import gzip

# Phylogenetic analysis
try:
    from Bio import Phylo, SeqIO
    from Bio.Phylo.TreeConstruction import DistanceCalculator, DistanceTreeConstructor
    from Bio.Align import MultipleSeqAlignment
    BIOPYTHON_AVAILABLE = True
except ImportError:
    BIOPYTHON_AVAILABLE = False
    print("⚠️ BioPython not available - phylogenetic features will be limited")

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class TaxonomicNode:
    """Represents a node in the taxonomic hierarchy"""
    taxid: int
    name: str
    rank: str
    parent_taxid: Optional[int] = None
    children: Set[int] = field(default_factory=set)
    scientific_name: str = ""
    common_names: List[str] = field(default_factory=list)
    synonyms: List[str] = field(default_factory=list)
    marine_habitat: bool = False
    depth_range: Optional[Tuple[float, float]] = None  # meters
    geographic_range: List[str] = field(default_factory=list)
    
    def __post_init__(self):
        if not self.scientific_name:
            self.scientific_name = self.name

@dataclass
class TaxonomicLineage:
    """Complete taxonomic lineage from root to species"""
    taxid: int
    lineage: List[TaxonomicNode]
    completeness_score: float = 0.0
    confidence_score: float = 0.0
    source: str = "unknown"
    last_updated: str = ""
    
    def get_lineage_string(self) -> str:
        """Get formatted lineage string"""
        return " > ".join([node.name for node in self.lineage])
    
    def get_rank_dict(self) -> Dict[str, str]:
        """Get lineage as rank -> name dictionary"""
        return {node.rank: node.name for node in self.lineage if node.rank}

class NCBITaxonomyClient:
    """Client for NCBI Taxonomy database integration"""
    
    def __init__(self, cache_dir: Path = Path("taxonomy_cache")):
        self.base_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
        self.cache_dir = cache_dir
        self.cache_dir.mkdir(exist_ok=True)
        self.rate_limit_delay = 0.34  # NCBI allows ~3 requests per second
        self.last_request_time = 0
        
        # Cache for taxonomic data
        self.taxonomy_cache = {}
        self.load_cache()
        
        logger.info("NCBI Taxonomy client initialized")
    
    def _rate_limit(self):
        """Enforce NCBI rate limiting"""
        current_time = time.time()
        time_since_last = current_time - self.last_request_time
        if time_since_last < self.rate_limit_delay:
            time.sleep(self.rate_limit_delay - time_since_last)
        self.last_request_time = time.time()
    
    def search_taxonomy(self, query: str, max_results: int = 10) -> List[Dict[str, Any]]:
        """Search NCBI taxonomy database"""
        
        if query in self.taxonomy_cache:
            return self.taxonomy_cache[query]
        
        self._rate_limit()
        
        try:
            # Search for taxonomy IDs
            search_url = f"{self.base_url}esearch.fcgi"
            search_params = {
                'db': 'taxonomy',
                'term': query,
                'retmax': max_results,
                'retmode': 'json'
            }
            
            response = requests.get(search_url, params=search_params, timeout=30)
            response.raise_for_status()
            
            search_data = response.json()
            taxids = search_data.get('esearchresult', {}).get('idlist', [])
            
            if not taxids:
                logger.warning(f"No taxonomy results found for: {query}")
                return []
            
            # Fetch detailed information
            results = []
            for taxid in taxids[:max_results]:
                tax_info = self.fetch_taxonomy_details(int(taxid))
                if tax_info:
                    results.append(tax_info)
            
            # Cache results
            self.taxonomy_cache[query] = results
            self.save_cache()
            
            logger.info(f"Found {len(results)} taxonomy results for: {query}")
            return results
            
        except Exception as e:
            logger.error(f"NCBI taxonomy search failed for '{query}': {e}")
            return []
    
    def fetch_taxonomy_details(self, taxid: int) -> Optional[Dict[str, Any]]:
        """Fetch detailed taxonomy information for a given taxid"""
        
        if taxid in self.taxonomy_cache:
            return self.taxonomy_cache[taxid]
        
        self._rate_limit()
        
        try:
            # Fetch taxonomy summary
            fetch_url = f"{self.base_url}efetch.fcgi"
            fetch_params = {
                'db': 'taxonomy',
                'id': taxid,
                'retmode': 'xml'
            }
            
            response = requests.get(fetch_url, params=fetch_params, timeout=30)
            response.raise_for_status()
            
            # Parse XML response (simplified - would use proper XML parsing in production)
            xml_content = response.text
            
            # Extract basic information (simplified parsing)
            tax_info = {
                'taxid': taxid,
                'scientific_name': self._extract_xml_field(xml_content, 'ScientificName'),
                'rank': self._extract_xml_field(xml_content, 'Rank'),
                'parent_taxid': self._extract_xml_field(xml_content, 'ParentTaxId'),
                'common_names': self._extract_xml_list(xml_content, 'CommonName'),
                'lineage': self._extract_lineage(xml_content),
                'marine_habitat': self._is_marine_organism(xml_content),
                'fetched_at': datetime.now().isoformat()
            }
            
            # Cache result
            self.taxonomy_cache[taxid] = tax_info
            self.save_cache()
            
            return tax_info
            
        except Exception as e:
            logger.error(f"Failed to fetch taxonomy details for taxid {taxid}: {e}")
            return None
    
    def _extract_xml_field(self, xml_content: str, field_name: str) -> Optional[str]:
        """Extract field from XML (simplified implementation)"""
        import re
        pattern = f'<{field_name}>(.*?)</{field_name}>'
        match = re.search(pattern, xml_content, re.IGNORECASE)
        return match.group(1) if match else None
    
    def _extract_xml_list(self, xml_content: str, field_name: str) -> List[str]:
        """Extract list of fields from XML"""
        import re
        pattern = f'<{field_name}>(.*?)</{field_name}>'
        matches = re.findall(pattern, xml_content, re.IGNORECASE)
        return matches
    
    def _extract_lineage(self, xml_content: str) -> List[Dict[str, str]]:
        """Extract taxonomic lineage from XML"""
        # Simplified lineage extraction
        lineage = []
        
        # Extract LineageEx section (simplified)
        import re
        lineage_pattern = r'<Taxon>(.*?)</Taxon>'
        taxon_matches = re.findall(lineage_pattern, xml_content, re.DOTALL)
        
        for taxon_xml in taxon_matches:
            taxid = self._extract_xml_field(taxon_xml, 'TaxId')
            name = self._extract_xml_field(taxon_xml, 'ScientificName')
            rank = self._extract_xml_field(taxon_xml, 'Rank')
            
            if taxid and name and rank:
                lineage.append({
                    'taxid': int(taxid),
                    'name': name,
                    'rank': rank
                })
        
        return lineage
    
    def _is_marine_organism(self, xml_content: str) -> bool:
        """Determine if organism is marine-associated"""
        marine_keywords = [
            'marine', 'ocean', 'sea', 'deep-sea', 'pelagic', 'benthic',
            'coral', 'reef', 'hydrothermal', 'abyssal', 'bathyal',
            'plankton', 'nekton', 'benthos'
        ]
        
        xml_lower = xml_content.lower()
        return any(keyword in xml_lower for keyword in marine_keywords)
    
    def load_cache(self):
        """Load taxonomy cache from file"""
        cache_file = self.cache_dir / "taxonomy_cache.pkl.gz"
        
        if cache_file.exists():
            try:
                with gzip.open(cache_file, 'rb') as f:
                    self.taxonomy_cache = pickle.load(f)
                logger.info(f"Loaded {len(self.taxonomy_cache)} cached taxonomy entries")
            except Exception as e:
                logger.warning(f"Failed to load taxonomy cache: {e}")
                self.taxonomy_cache = {}
    
    def save_cache(self):
        """Save taxonomy cache to file"""
        cache_file = self.cache_dir / "taxonomy_cache.pkl.gz"
        
        try:
            with gzip.open(cache_file, 'wb') as f:
                pickle.dump(self.taxonomy_cache, f)
        except Exception as e:
            logger.warning(f"Failed to save taxonomy cache: {e}")

class TaxonomicHierarchyManager:
    """Advanced taxonomic hierarchy management for marine organisms"""
    
    def __init__(self, use_ncbi: bool = True, cache_dir: Path = Path("taxonomy_cache")):
        self.use_ncbi = use_ncbi
        self.cache_dir = cache_dir
        self.cache_dir.mkdir(exist_ok=True)
        
        # Initialize NCBI client
        if use_ncbi:
            self.ncbi_client = NCBITaxonomyClient(cache_dir)
        else:
            self.ncbi_client = None
        
        # Local taxonomy database
        self.local_taxonomy = {}
        self.hierarchy_graph = nx.DiGraph()
        
        # Marine organism knowledge base
        self.marine_organisms = self._load_marine_knowledge_base()
        
        # Standard taxonomic ranks
        self.standard_ranks = [
            'superkingdom', 'kingdom', 'phylum', 'class', 'order',
            'family', 'genus', 'species', 'subspecies'
        ]
        
        logger.info("Taxonomic Hierarchy Manager initialized")
    
    def _load_marine_knowledge_base(self) -> Dict[str, Dict[str, Any]]:
        """Load marine organism knowledge base"""
        
        # Built-in marine organism database
        marine_db = {
            'Alteromonas macleodii': {
                'kingdom': 'Bacteria',
                'phylum': 'Proteobacteria',
                'class': 'Gammaproteobacteria',
                'order': 'Alteromonadales',
                'family': 'Alteromonadaceae',
                'genus': 'Alteromonas',
                'species': 'Alteromonas macleodii',
                'habitat': 'marine',
                'depth_range': (0, 6000),
                'common_names': ['Marine bacterium'],
                'characteristics': ['Heterotrophic', 'Motile', 'Psychrotolerant']
            },
            'Calanus finmarchicus': {
                'kingdom': 'Eukaryota',
                'phylum': 'Arthropoda',
                'class': 'Hexanauplia',
                'order': 'Calanoida',
                'family': 'Calanidae',
                'genus': 'Calanus',
                'species': 'Calanus finmarchicus',
                'habitat': 'marine_pelagic',
                'depth_range': (0, 2000),
                'common_names': ['North Atlantic copepod'],
                'characteristics': ['Zooplankton', 'Diel vertical migration']
            },
            'Pyrococcus furiosus': {
                'kingdom': 'Archaea',
                'phylum': 'Euryarchaeota',
                'class': 'Thermococci',
                'order': 'Thermococcales',
                'family': 'Thermococcaceae',
                'genus': 'Pyrococcus',
                'species': 'Pyrococcus furiosus',
                'habitat': 'hydrothermal_vents',
                'depth_range': (2000, 4000),
                'common_names': ['Hyperthermophilic archaeon'],
                'characteristics': ['Extreme thermophile', 'Anaerobic', 'Organotrophic']
            }
        }
        
        return marine_db
    
    def resolve_taxonomy(self, organism_name: str, confidence_threshold: float = 0.7) -> Optional[TaxonomicLineage]:
        """Resolve complete taxonomic lineage for an organism"""
        
        # First check local marine database
        if organism_name in self.marine_organisms:
            local_data = self.marine_organisms[organism_name]
            lineage_nodes = []
            
            for rank in self.standard_ranks:
                if rank in local_data:
                    node = TaxonomicNode(
                        taxid=hash(local_data[rank]) % 1000000,  # Generate pseudo-taxid
                        name=local_data[rank],
                        rank=rank,
                        scientific_name=local_data[rank],
                        marine_habitat=True,
                        depth_range=local_data.get('depth_range'),
                        common_names=local_data.get('common_names', [])
                    )
                    lineage_nodes.append(node)
            
            if lineage_nodes:
                lineage = TaxonomicLineage(
                    taxid=lineage_nodes[-1].taxid,
                    lineage=lineage_nodes,
                    completeness_score=1.0,
                    confidence_score=0.95,  # High confidence for curated data
                    source="marine_knowledge_base",
                    last_updated=datetime.now().isoformat()
                )
                
                logger.info(f"Resolved taxonomy from local database: {organism_name}")
                return lineage
        
        # Query NCBI if available
        if self.ncbi_client:
            ncbi_results = self.ncbi_client.search_taxonomy(organism_name, max_results=5)
            
            if ncbi_results:
                best_match = ncbi_results[0]  # Take first result
                
                lineage_nodes = []
                for lineage_item in best_match.get('lineage', []):
                    node = TaxonomicNode(
                        taxid=lineage_item['taxid'],
                        name=lineage_item['name'],
                        rank=lineage_item['rank'],
                        scientific_name=lineage_item['name'],
                        marine_habitat=best_match.get('marine_habitat', False)
                    )
                    lineage_nodes.append(node)
                
                if lineage_nodes:
                    lineage = TaxonomicLineage(
                        taxid=best_match['taxid'],
                        lineage=lineage_nodes,
                        completeness_score=self._calculate_completeness(lineage_nodes),
                        confidence_score=0.8,  # NCBI data is reliable
                        source="ncbi_taxonomy",
                        last_updated=datetime.now().isoformat()
                    )
                    
                    logger.info(f"Resolved taxonomy from NCBI: {organism_name}")
                    return lineage
        
        # Fallback: partial resolution based on name patterns
        return self._partial_taxonomy_resolution(organism_name)
    
    def _partial_taxonomy_resolution(self, organism_name: str) -> Optional[TaxonomicLineage]:
        """Attempt partial taxonomy resolution using name patterns"""
        
        lineage_nodes = []
        
        # Basic pattern matching for marine organisms
        marine_patterns = {
            'bacteria': ('Bacteria', 'superkingdom'),
            'archaea': ('Archaea', 'superkingdom'),
            'diatom': ('Eukaryota', 'superkingdom'),
            'copepod': ('Arthropoda', 'phylum'),
            'krill': ('Arthropoda', 'phylum'),
            'fish': ('Chordata', 'phylum'),
            'coral': ('Cnidaria', 'phylum'),
        }
        
        name_lower = organism_name.lower()
        
        # Check for pattern matches
        for pattern, (taxon_name, rank) in marine_patterns.items():
            if pattern in name_lower:
                node = TaxonomicNode(
                    taxid=hash(taxon_name) % 1000000,
                    name=taxon_name,
                    rank=rank,
                    scientific_name=taxon_name,
                    marine_habitat=True
                )
                lineage_nodes.append(node)
                break
        
        # Add species-level node
        species_node = TaxonomicNode(
            taxid=hash(organism_name) % 1000000,
            name=organism_name,
            rank='species',
            scientific_name=organism_name,
            marine_habitat=True
        )
        lineage_nodes.append(species_node)
        
        if lineage_nodes:
            lineage = TaxonomicLineage(
                taxid=species_node.taxid,
                lineage=lineage_nodes,
                completeness_score=0.3,  # Low completeness for pattern matching
                confidence_score=0.4,    # Low confidence
                source="pattern_matching",
                last_updated=datetime.now().isoformat()
            )
            
            logger.info(f"Partial taxonomy resolution: {organism_name}")
            return lineage
        
        return None
    
    def _calculate_completeness(self, lineage_nodes: List[TaxonomicNode]) -> float:
        """Calculate completeness score for taxonomic lineage"""
        
        present_ranks = {node.rank for node in lineage_nodes}
        standard_ranks_set = set(self.standard_ranks)
        
        # Calculate how many standard ranks are present
        completeness = len(present_ranks.intersection(standard_ranks_set)) / len(standard_ranks_set)
        
        return completeness
    
    def build_phylogenetic_tree(self, taxonomic_lineages: List[TaxonomicLineage]) -> Optional[Any]:
        """Build phylogenetic tree from taxonomic lineages"""
        
        if not BIOPYTHON_AVAILABLE:
            logger.warning("BioPython not available - cannot build phylogenetic tree")
            return None
        
        try:
            # Create a simple taxonomic tree structure
            tree_data = {}
            
            for lineage in taxonomic_lineages:
                current_level = tree_data
                
                for node in lineage.lineage:
                    if node.name not in current_level:
                        current_level[node.name] = {}
                    current_level = current_level[node.name]
            
            # Convert to Newick format (simplified)
            newick_string = self._dict_to_newick(tree_data)
            
            # Parse with BioPython
            from io import StringIO
            tree = Phylo.read(StringIO(newick_string), "newick")
            
            logger.info(f"Built phylogenetic tree with {len(taxonomic_lineages)} lineages")
            return tree
            
        except Exception as e:
            logger.error(f"Failed to build phylogenetic tree: {e}")
            return None
    
    def _dict_to_newick(self, tree_dict: Dict[str, Any], name: str = "root") -> str:
        """Convert dictionary tree structure to Newick format"""
        
        if not tree_dict:
            return name
        
        children = []
        for child_name, child_dict in tree_dict.items():
            child_newick = self._dict_to_newick(child_dict, child_name)
            children.append(child_newick)
        
        if children:
            return f"({','.join(children)}){name}"
        else:
            return name
    
    def validate_marine_taxonomy(self, lineage: TaxonomicLineage) -> Dict[str, Any]:
        """Validate taxonomic lineage for marine organisms"""
        
        validation_results = {
            'is_valid': True,
            'confidence_score': lineage.confidence_score,
            'warnings': [],
            'suggestions': [],
            'marine_relevance': 0.0
        }
        
        # Check for marine relevance
        marine_keywords = ['marine', 'ocean', 'sea', 'deep', 'pelagic', 'benthic']
        marine_score = 0.0
        
        for node in lineage.lineage:
            node_text = f"{node.name} {' '.join(node.common_names)}".lower()
            marine_matches = sum(1 for keyword in marine_keywords if keyword in node_text)
            marine_score += marine_matches / len(marine_keywords)
        
        validation_results['marine_relevance'] = min(marine_score, 1.0)
        
        # Check completeness
        if lineage.completeness_score < 0.7:
            validation_results['warnings'].append("Incomplete taxonomic lineage")
            validation_results['suggestions'].append("Consider manual curation")
        
        # Check confidence
        if lineage.confidence_score < 0.6:
            validation_results['warnings'].append("Low confidence classification")
            validation_results['suggestions'].append("Verify with additional references")
        
        # Marine-specific validation
        if validation_results['marine_relevance'] < 0.3:
            validation_results['warnings'].append("Low marine relevance")
            validation_results['suggestions'].append("Verify marine habitat association")
        
        return validation_results
    
    def get_taxonomic_consensus(self, lineages: List[TaxonomicLineage]) -> TaxonomicLineage:
        """Build consensus taxonomy from multiple lineage predictions"""
        
        if not lineages:
            raise ValueError("No lineages provided for consensus")
        
        if len(lineages) == 1:
            return lineages[0]
        
        # Collect all nodes by rank
        rank_nodes = defaultdict(list)
        
        for lineage in lineages:
            for node in lineage.lineage:
                if node.rank:
                    rank_nodes[node.rank].append(node)
        
        # Build consensus lineage
        consensus_nodes = []
        
        for rank in self.standard_ranks:
            if rank in rank_nodes:
                nodes = rank_nodes[rank]
                
                # Find most common name for this rank
                name_counts = Counter(node.name for node in nodes)
                most_common_name, count = name_counts.most_common(1)[0]
                
                # Calculate consensus confidence
                consensus_confidence = count / len(nodes)
                
                if consensus_confidence >= 0.5:  # Majority agreement
                    # Create consensus node
                    consensus_node = TaxonomicNode(
                        taxid=nodes[0].taxid,  # Use first taxid
                        name=most_common_name,
                        rank=rank,
                        scientific_name=most_common_name,
                        marine_habitat=any(node.marine_habitat for node in nodes)
                    )
                    consensus_nodes.append(consensus_node)
        
        # Calculate overall consensus scores
        avg_completeness = sum(lineage.completeness_score for lineage in lineages) / len(lineages)
        avg_confidence = sum(lineage.confidence_score for lineage in lineages) / len(lineages)
        
        consensus_lineage = TaxonomicLineage(
            taxid=consensus_nodes[-1].taxid if consensus_nodes else 0,
            lineage=consensus_nodes,
            completeness_score=avg_completeness,
            confidence_score=avg_confidence,
            source=f"consensus_of_{len(lineages)}_predictions",
            last_updated=datetime.now().isoformat()
        )
        
        logger.info(f"Built consensus taxonomy from {len(lineages)} predictions")
        return consensus_lineage
    
    def export_taxonomy_report(self, lineages: List[TaxonomicLineage], output_file: str = "taxonomy_report.json") -> Dict[str, Any]:
        """Export comprehensive taxonomy report"""
        
        report = {
            'summary': {
                'total_lineages': len(lineages),
                'unique_species': len(set(lineage.lineage[-1].name for lineage in lineages if lineage.lineage)),
                'average_completeness': sum(lineage.completeness_score for lineage in lineages) / len(lineages) if lineages else 0,
                'average_confidence': sum(lineage.confidence_score for lineage in lineages) / len(lineages) if lineages else 0,
                'marine_organisms': sum(1 for lineage in lineages if any(node.marine_habitat for node in lineage.lineage)),
                'generated_at': datetime.now().isoformat()
            },
            'taxonomic_distribution': {},
            'quality_metrics': {
                'high_confidence': sum(1 for lineage in lineages if lineage.confidence_score >= 0.8),
                'medium_confidence': sum(1 for lineage in lineages if 0.5 <= lineage.confidence_score < 0.8),
                'low_confidence': sum(1 for lineage in lineages if lineage.confidence_score < 0.5),
                'complete_lineages': sum(1 for lineage in lineages if lineage.completeness_score >= 0.8)
            },
            'detailed_lineages': []
        }
        
        # Taxonomic distribution by rank
        for rank in self.standard_ranks:
            rank_distribution = defaultdict(int)
            
            for lineage in lineages:
                for node in lineage.lineage:
                    if node.rank == rank:
                        rank_distribution[node.name] += 1
            
            if rank_distribution:
                report['taxonomic_distribution'][rank] = dict(rank_distribution)
        
        # Detailed lineage information
        for lineage in lineages:
            lineage_info = {
                'taxid': lineage.taxid,
                'lineage_string': lineage.get_lineage_string(),
                'completeness_score': lineage.completeness_score,
                'confidence_score': lineage.confidence_score,
                'source': lineage.source,
                'marine_relevance': any(node.marine_habitat for node in lineage.lineage),
                'ranks': lineage.get_rank_dict()
            }
            report['detailed_lineages'].append(lineage_info)
        
        # Save report
        with open(output_file, 'w') as f:
            json.dump(report, f, indent=2, default=str)
        
        logger.info(f"Taxonomy report exported to {output_file}")
        return report

# Demo and testing functions
async def demo_taxonomic_hierarchy():
    """Demonstration of taxonomic hierarchy management"""
    
    print("🌳 Taxonomic Hierarchy Manager Demo")
    print("=" * 45)
    
    # Initialize manager
    hierarchy_manager = TaxonomicHierarchyManager(use_ncbi=False)  # Disable NCBI for demo
    
    # Test organisms
    test_organisms = [
        'Alteromonas macleodii',
        'Calanus finmarchicus',
        'Pyrococcus furiosus',
        'Unknown marine bacterium',
        'Deep-sea copepod'
    ]
    
    lineages = []
    
    print("\n🔍 Resolving taxonomic lineages...")
    
    for organism in test_organisms:
        print(f"\n📋 Processing: {organism}")
        
        lineage = hierarchy_manager.resolve_taxonomy(organism)
        
        if lineage:
            print(f"   ✅ Lineage: {lineage.get_lineage_string()}")
            print(f"   📊 Completeness: {lineage.completeness_score:.2f}")
            print(f"   🎯 Confidence: {lineage.confidence_score:.2f}")
            print(f"   📚 Source: {lineage.source}")
            
            lineages.append(lineage)
            
            # Validate marine relevance
            validation = hierarchy_manager.validate_marine_taxonomy(lineage)
            print(f"   🌊 Marine relevance: {validation['marine_relevance']:.2f}")
            
            if validation['warnings']:
                print(f"   ⚠️  Warnings: {', '.join(validation['warnings'])}")
        else:
            print(f"   ❌ Could not resolve taxonomy")
    
    print(f"\n📊 Successfully resolved {len(lineages)} taxonomic lineages")
    
    # Build consensus if multiple lineages for same organism
    if len(lineages) >= 2:
        print("\n🤝 Building taxonomic consensus...")
        try:
            consensus = hierarchy_manager.get_taxonomic_consensus(lineages[:2])
            print(f"   ✅ Consensus: {consensus.get_lineage_string()}")
            print(f"   📊 Consensus confidence: {consensus.confidence_score:.2f}")
        except Exception as e:
            print(f"   ❌ Consensus failed: {e}")
    
    # Export taxonomy report
    print("\n📋 Generating taxonomy report...")
    
    report = hierarchy_manager.export_taxonomy_report(lineages, "demo_taxonomy_report.json")
    
    print(f"   ✅ Report generated:")
    print(f"      Total lineages: {report['summary']['total_lineages']}")
    print(f"      Unique species: {report['summary']['unique_species']}")
    print(f"      Average completeness: {report['summary']['average_completeness']:.2f}")
    print(f"      Marine organisms: {report['summary']['marine_organisms']}")
    
    # Display taxonomic distribution
    if 'kingdom' in report['taxonomic_distribution']:
        print(f"\n🏰 Kingdom distribution:")
        for kingdom, count in report['taxonomic_distribution']['kingdom'].items():
            print(f"      {kingdom}: {count}")
    
    print("\n🎉 Taxonomic hierarchy demo completed!")

if __name__ == "__main__":
    import asyncio
    asyncio.run(demo_taxonomic_hierarchy())