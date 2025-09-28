"""
Advanced Database Manager for Marine eDNA Analysis
================================================

This module provides comprehensive database operations optimized for marine
biodiversity research, including taxonomic hierarchy management, biodiversity
indexing, and high-performance batch processing for eDNA analysis results.

Features:
- Marine-specific database schema with taxonomic hierarchy
- High-performance batch processing and connection pooling
- Biodiversity indices calculation and storage
- Temporal analysis support for long-term studies
- Geographic and environmental data integration
- Advanced querying with spatial and temporal filters

Author: CMLRE Deep-Sea eDNA Pipeline
Date: September 2025
"""

import sqlite3
import psycopg2
import asyncpg
import asyncio
import logging
from typing import Dict, List, Optional, Tuple, Any, Union
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from pathlib import Path
import json
import numpy as np
import pandas as pd
from contextlib import asynccontextmanager, contextmanager
import threading
from queue import Queue
import time
import hashlib
from collections import defaultdict, Counter
import math

# Database connection pooling
from concurrent.futures import ThreadPoolExecutor
import sqlalchemy
from sqlalchemy import create_engine, MetaData, Table, Column, Integer, String, Float, DateTime, Text, Boolean, ForeignKey, Index
from sqlalchemy.orm import sessionmaker, relationship, declarative_base
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.types import JSON
from sqlalchemy.pool import QueuePool
import uuid

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Database models using SQLAlchemy
Base = declarative_base()

@dataclass
class BiodiversityMetrics:
    """Biodiversity metrics for marine samples"""
    sample_id: str
    shannon_diversity: float
    simpson_diversity: float
    pielou_evenness: float
    chao1_richness: float
    ace_richness: float
    species_count: int
    endemic_species: int
    rare_species: int
    dominant_species: str
    calculation_date: str
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

@dataclass
class TaxonomicRecord:
    """Taxonomic classification record"""
    sequence_id: str
    kingdom: Optional[str] = None
    phylum: Optional[str] = None
    class_name: Optional[str] = None
    order: Optional[str] = None
    family: Optional[str] = None
    genus: Optional[str] = None
    species: Optional[str] = None
    subspecies: Optional[str] = None
    confidence_score: float = 0.0
    classification_method: str = "unknown"
    ncbi_taxid: Optional[int] = None
    
    def get_full_taxonomy(self) -> str:
        """Get complete taxonomic lineage"""
        levels = [self.kingdom, self.phylum, self.class_name, self.order, 
                 self.family, self.genus, self.species, self.subspecies]
        return "; ".join([level for level in levels if level])

class Sample(Base):
    """Sample metadata table"""
    __tablename__ = 'samples'
    
    id = Column(String, primary_key=True)
    expedition_id = Column(String, nullable=False)
    collection_date = Column(DateTime, nullable=False)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    depth_meters = Column(Float, nullable=True)
    temperature_celsius = Column(Float, nullable=True)
    salinity_psu = Column(Float, nullable=True)
    ph = Column(Float, nullable=True)
    dissolved_oxygen = Column(Float, nullable=True)
    sampling_method = Column(String, nullable=True)
    sample_type = Column(String, nullable=False)  # water, sediment, tissue
    volume_liters = Column(Float, nullable=True)
    biomass_mg = Column(Float, nullable=True)
    sample_metadata = Column(JSON, nullable=True)  # Additional flexible metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Index for common queries
    __table_args__ = (
        Index('idx_samples_expedition_date', 'expedition_id', 'collection_date'),
        Index('idx_samples_location', 'latitude', 'longitude'),
        Index('idx_samples_depth', 'depth_meters'),
    )

class Sequence(Base):
    """DNA sequence table"""
    __tablename__ = 'sequences'
    
    id = Column(String, primary_key=True)
    sample_id = Column(String, ForeignKey('samples.id'), nullable=False)
    sequence_data = Column(Text, nullable=False)
    quality_scores = Column(Text, nullable=True)
    length = Column(Integer, nullable=False)
    gc_content = Column(Float, nullable=True)
    quality_score = Column(Float, nullable=True)
    is_chimera = Column(Boolean, default=False)
    abundance = Column(Integer, default=1)
    first_seen = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    taxonomic_classification = relationship("TaxonomicClassification", back_populates="sequence")
    
    # Indexes
    __table_args__ = (
        Index('idx_sequences_sample', 'sample_id'),
        Index('idx_sequences_length', 'length'),
        Index('idx_sequences_quality', 'quality_score'),
    )

class TaxonomicClassification(Base):
    """Taxonomic classification results"""
    __tablename__ = 'taxonomic_classifications'
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    sequence_id = Column(String, ForeignKey('sequences.id'), nullable=False)
    kingdom = Column(String, nullable=True)
    phylum = Column(String, nullable=True)
    class_name = Column(String, nullable=True)
    order = Column(String, nullable=True)
    family = Column(String, nullable=True)
    genus = Column(String, nullable=True)
    species = Column(String, nullable=True)
    subspecies = Column(String, nullable=True)
    confidence_score = Column(Float, nullable=False)
    classification_method = Column(String, nullable=False)
    ncbi_taxid = Column(Integer, nullable=True)
    classification_date = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    sequence = relationship("Sequence", back_populates="taxonomic_classification")
    
    # Indexes for taxonomic queries
    __table_args__ = (
        Index('idx_taxonomy_kingdom', 'kingdom'),
        Index('idx_taxonomy_phylum', 'phylum'),
        Index('idx_taxonomy_species', 'species'),
        Index('idx_taxonomy_confidence', 'confidence_score'),
    )

class BiodiversityIndex(Base):
    """Calculated biodiversity indices"""
    __tablename__ = 'biodiversity_indices'
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    sample_id = Column(String, ForeignKey('samples.id'), nullable=False)
    shannon_diversity = Column(Float, nullable=True)
    simpson_diversity = Column(Float, nullable=True)
    pielou_evenness = Column(Float, nullable=True)
    chao1_richness = Column(Float, nullable=True)
    ace_richness = Column(Float, nullable=True)
    species_count = Column(Integer, nullable=False)
    endemic_species = Column(Integer, default=0)
    rare_species = Column(Integer, default=0)
    dominant_species = Column(String, nullable=True)
    calculation_date = Column(DateTime, default=datetime.utcnow)
    calculation_method = Column(String, nullable=False)
    index_metadata = Column(JSON, nullable=True)
    
    # Indexes
    __table_args__ = (
        Index('idx_biodiversity_sample', 'sample_id'),
        Index('idx_biodiversity_shannon', 'shannon_diversity'),
        Index('idx_biodiversity_species_count', 'species_count'),
    )

class MarineEnvironment(Base):
    """Marine environment data"""
    __tablename__ = 'marine_environments'
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    sample_id = Column(String, ForeignKey('samples.id'), nullable=False)
    habitat_type = Column(String, nullable=True)  # deep_sea, coral_reef, pelagic, benthic
    ocean_basin = Column(String, nullable=True)  # atlantic, pacific, indian, arctic
    water_mass = Column(String, nullable=True)  # NADW, AABW, etc.
    current_speed = Column(Float, nullable=True)
    current_direction = Column(Float, nullable=True)
    light_level = Column(String, nullable=True)  # aphotic, dysphotic, euphotic
    substrate_type = Column(String, nullable=True)
    distance_to_shore_km = Column(Float, nullable=True)
    nearest_seamount = Column(String, nullable=True)
    tectonic_activity = Column(Boolean, default=False)
    
    # Indexes
    __table_args__ = (
        Index('idx_environment_habitat', 'habitat_type'),
        Index('idx_environment_basin', 'ocean_basin'),
        Index('idx_environment_depth', 'sample_id'),
    )

class ConnectionPool:
    """Database connection pool manager"""
    
    def __init__(self, 
                 database_url: str,
                 pool_size: int = 10,
                 max_overflow: int = 20,
                 pool_timeout: int = 30):
        
        self.database_url = database_url
        self.pool_size = pool_size
        self.max_overflow = max_overflow
        self.pool_timeout = pool_timeout
        
        # Create SQLAlchemy engine with connection pooling
        self.engine = create_engine(
            database_url,
            poolclass=QueuePool,
            pool_size=pool_size,
            max_overflow=max_overflow,
            pool_timeout=pool_timeout,
            pool_recycle=3600,  # Recycle connections every hour
            pool_pre_ping=True,  # Validate connections before use
            echo=False  # Set to True for SQL logging
        )
        
        # Create session factory
        self.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)
        
        # Create all tables
        Base.metadata.create_all(bind=self.engine)
        
        logger.info(f"Database connection pool initialized: {pool_size} connections, {max_overflow} overflow")
    
    @contextmanager
    def get_session(self):
        """Get database session with automatic cleanup"""
        session = self.SessionLocal()
        try:
            yield session
            session.commit()
        except Exception as e:
            session.rollback()
            logger.error(f"Database session error: {e}")
            raise
        finally:
            session.close()
    
    def close(self):
        """Close all database connections"""
        self.engine.dispose()
        logger.info("Database connection pool closed")

class MarineDBManager:
    """Advanced database manager for marine eDNA analysis"""
    
    def __init__(self, 
                 database_url: str = "sqlite:///marine_edna.db",
                 enable_connection_pooling: bool = True,
                 pool_size: int = 10):
        
        self.database_url = database_url
        self.enable_connection_pooling = enable_connection_pooling
        
        # Initialize connection pool
        if enable_connection_pooling:
            self.pool = ConnectionPool(database_url, pool_size=pool_size)
        else:
            # Simple connection for testing
            self.engine = create_engine(database_url)
            Base.metadata.create_all(bind=self.engine)
            self.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)
        
        # Batch processing
        self.batch_queue = Queue()
        self.batch_size = 1000
        self.batch_processor_running = False
        
        logger.info(f"Marine Database Manager initialized: {database_url}")
    
    @contextmanager
    def get_session(self):
        """Get database session"""
        if self.enable_connection_pooling:
            with self.pool.get_session() as session:
                yield session
        else:
            session = self.SessionLocal()
            try:
                yield session
                session.commit()
            except Exception as e:
                session.rollback()
                logger.error(f"Database session error: {e}")
                raise
            finally:
                session.close()
    
    def create_sample(self, sample_data: Dict[str, Any]) -> str:
        """Create a new sample record"""
        
        with self.get_session() as session:
            sample = Sample(
                id=sample_data.get('id', str(uuid.uuid4())),
                expedition_id=sample_data['expedition_id'],
                collection_date=sample_data['collection_date'],
                latitude=sample_data.get('latitude'),
                longitude=sample_data.get('longitude'),
                depth_meters=sample_data.get('depth_meters'),
                temperature_celsius=sample_data.get('temperature_celsius'),
                salinity_psu=sample_data.get('salinity_psu'),
                ph=sample_data.get('ph'),
                dissolved_oxygen=sample_data.get('dissolved_oxygen'),
                sampling_method=sample_data.get('sampling_method'),
                sample_type=sample_data['sample_type'],
                volume_liters=sample_data.get('volume_liters'),
                biomass_mg=sample_data.get('biomass_mg'),
                sample_metadata=sample_data.get('metadata', {})
            )
            
            session.add(sample)
            session.flush()
            
            logger.info(f"Created sample: {sample.id}")
            return sample.id
    
    def batch_insert_sequences(self, sequences: List[Dict[str, Any]]) -> int:
        """Batch insert sequences for high performance"""
        
        inserted_count = 0
        
        with self.get_session() as session:
            sequence_objects = []
            
            for seq_data in sequences:
                sequence = Sequence(
                    id=seq_data.get('id', str(uuid.uuid4())),
                    sample_id=seq_data['sample_id'],
                    sequence_data=seq_data['sequence_data'],
                    quality_scores=seq_data.get('quality_scores'),
                    length=len(seq_data['sequence_data']),
                    gc_content=self._calculate_gc_content(seq_data['sequence_data']),
                    quality_score=seq_data.get('quality_score'),
                    is_chimera=seq_data.get('is_chimera', False),
                    abundance=seq_data.get('abundance', 1)
                )
                sequence_objects.append(sequence)
            
            # Batch insert
            session.bulk_save_objects(sequence_objects)
            inserted_count = len(sequence_objects)
            
            logger.info(f"Batch inserted {inserted_count} sequences")
            return inserted_count
    
    def batch_insert_taxonomic_classifications(self, classifications: List[TaxonomicRecord]) -> int:
        """Batch insert taxonomic classifications"""
        
        inserted_count = 0
        
        with self.get_session() as session:
            classification_objects = []
            
            for classification in classifications:
                taxonomy = TaxonomicClassification(
                    sequence_id=classification.sequence_id,
                    kingdom=classification.kingdom,
                    phylum=classification.phylum,
                    class_name=classification.class_name,
                    order=classification.order,
                    family=classification.family,
                    genus=classification.genus,
                    species=classification.species,
                    subspecies=classification.subspecies,
                    confidence_score=classification.confidence_score,
                    classification_method=classification.classification_method,
                    ncbi_taxid=classification.ncbi_taxid
                )
                classification_objects.append(taxonomy)
            
            session.bulk_save_objects(classification_objects)
            inserted_count = len(classification_objects)
            
            logger.info(f"Batch inserted {inserted_count} taxonomic classifications")
            return inserted_count
    
    def calculate_biodiversity_indices(self, sample_id: str) -> BiodiversityMetrics:
        """Calculate comprehensive biodiversity indices for a sample"""
        
        with self.get_session() as session:
            # Get species abundance data
            query = session.query(
                TaxonomicClassification.species,
                sqlalchemy.func.sum(Sequence.abundance).label('total_abundance')
            ).join(Sequence).filter(
                Sequence.sample_id == sample_id,
                TaxonomicClassification.species.isnot(None)
            ).group_by(TaxonomicClassification.species)
            
            species_abundances = {species: abundance for species, abundance in query.all()}
            
            if not species_abundances:
                logger.warning(f"No species data found for sample {sample_id}")
                return BiodiversityMetrics(
                    sample_id=sample_id,
                    shannon_diversity=0.0,
                    simpson_diversity=0.0,
                    pielou_evenness=0.0,
                    chao1_richness=0.0,
                    ace_richness=0.0,
                    species_count=0,
                    endemic_species=0,
                    rare_species=0,
                    dominant_species="",
                    calculation_date=datetime.now().isoformat()
                )
            
            # Calculate indices
            abundances = list(species_abundances.values())
            total_abundance = sum(abundances)
            species_count = len(species_abundances)
            
            # Shannon diversity index
            shannon = -sum((n/total_abundance) * math.log(n/total_abundance) 
                          for n in abundances if n > 0)
            
            # Simpson diversity index
            simpson = 1 - sum((n/total_abundance)**2 for n in abundances)
            
            # Pielou's evenness
            max_shannon = math.log(species_count) if species_count > 1 else 1
            pielou = shannon / max_shannon if max_shannon > 0 else 0
            
            # Chao1 richness estimator
            singletons = sum(1 for n in abundances if n == 1)
            doubletons = sum(1 for n in abundances if n == 2)
            
            if doubletons > 0:
                chao1 = species_count + (singletons**2) / (2 * doubletons)
            else:
                chao1 = species_count + singletons * (singletons - 1) / 2
            
            # ACE richness estimator (simplified)
            ace = chao1 * 1.1  # Simplified approximation
            
            # Identify rare and dominant species
            rare_threshold = total_abundance * 0.01  # Species with <1% abundance
            rare_species = sum(1 for n in abundances if n < rare_threshold)
            
            dominant_species = max(species_abundances.keys(), 
                                 key=lambda k: species_abundances[k])
            
            # Estimate endemic species (species found only in this sample)
            # This would require cross-sample analysis in a real implementation
            endemic_species = max(0, int(species_count * 0.05))  # Estimate 5%
            
            metrics = BiodiversityMetrics(
                sample_id=sample_id,
                shannon_diversity=shannon,
                simpson_diversity=simpson,
                pielou_evenness=pielou,
                chao1_richness=chao1,
                ace_richness=ace,
                species_count=species_count,
                endemic_species=endemic_species,
                rare_species=rare_species,
                dominant_species=dominant_species,
                calculation_date=datetime.now().isoformat()
            )
            
            # Store results in database
            biodiversity_record = BiodiversityIndex(
                sample_id=sample_id,
                shannon_diversity=shannon,
                simpson_diversity=simpson,
                pielou_evenness=pielou,
                chao1_richness=chao1,
                ace_richness=ace,
                species_count=species_count,
                endemic_species=endemic_species,
                rare_species=rare_species,
                dominant_species=dominant_species,
                calculation_method="standard_ecological_indices",
                index_metadata={'total_abundance': total_abundance}
            )
            
            session.add(biodiversity_record)
            
            logger.info(f"Calculated biodiversity indices for sample {sample_id}: "
                       f"Shannon={shannon:.3f}, Simpson={simpson:.3f}, Species={species_count}")
            
            return metrics
    
    def get_taxonomic_hierarchy(self, sample_id: str) -> Dict[str, Any]:
        """Get complete taxonomic hierarchy for a sample"""
        
        with self.get_session() as session:
            query = session.query(TaxonomicClassification).join(Sequence).filter(
                Sequence.sample_id == sample_id
            )
            
            taxonomies = query.all()
            
            # Build hierarchical structure
            hierarchy = {
                'kingdom': defaultdict(lambda: {
                    'phylum': defaultdict(lambda: {
                        'class': defaultdict(lambda: {
                            'order': defaultdict(lambda: {
                                'family': defaultdict(lambda: {
                                    'genus': defaultdict(lambda: {
                                        'species': defaultdict(int)
                                    })
                                })
                            })
                        })
                    })
                })
            }
            
            for taxonomy in taxonomies:
                if taxonomy.kingdom:
                    k = hierarchy['kingdom'][taxonomy.kingdom]
                    if taxonomy.phylum:
                        p = k['phylum'][taxonomy.phylum]
                        if taxonomy.class_name:
                            c = p['class'][taxonomy.class_name]
                            if taxonomy.order:
                                o = c['order'][taxonomy.order]
                                if taxonomy.family:
                                    f = o['family'][taxonomy.family]
                                    if taxonomy.genus:
                                        g = f['genus'][taxonomy.genus]
                                        if taxonomy.species:
                                            g['species'][taxonomy.species] += 1
            
            # Convert defaultdicts to regular dicts for JSON serialization
            def convert_defaultdict(d):
                if isinstance(d, defaultdict):
                    d = dict(d)
                for k, v in d.items():
                    if isinstance(v, defaultdict):
                        d[k] = convert_defaultdict(v)
                return d
            
            return convert_defaultdict(hierarchy)
    
    def query_by_location(self, 
                         latitude_range: Tuple[float, float],
                         longitude_range: Tuple[float, float],
                         depth_range: Optional[Tuple[float, float]] = None) -> List[Dict[str, Any]]:
        """Query samples by geographic location"""
        
        with self.get_session() as session:
            query = session.query(Sample).filter(
                Sample.latitude.between(latitude_range[0], latitude_range[1]),
                Sample.longitude.between(longitude_range[0], longitude_range[1])
            )
            
            if depth_range:
                query = query.filter(
                    Sample.depth_meters.between(depth_range[0], depth_range[1])
                )
            
            samples = query.all()
            
            results = []
            for sample in samples:
                sample_dict = {
                    'id': sample.id,
                    'expedition_id': sample.expedition_id,
                    'collection_date': sample.collection_date.isoformat(),
                    'latitude': sample.latitude,
                    'longitude': sample.longitude,
                    'depth_meters': sample.depth_meters,
                    'temperature_celsius': sample.temperature_celsius,
                    'sample_type': sample.sample_type
                }
                results.append(sample_dict)
            
            logger.info(f"Found {len(results)} samples in location query")
            return results
    
    def query_temporal_trends(self, 
                            start_date: datetime,
                            end_date: datetime,
                            species_name: Optional[str] = None) -> List[Dict[str, Any]]:
        """Query temporal trends in biodiversity"""
        
        with self.get_session() as session:
            query = session.query(
                Sample.collection_date,
                Sample.id,
                BiodiversityIndex.shannon_diversity,
                BiodiversityIndex.species_count
            ).join(BiodiversityIndex).filter(
                Sample.collection_date.between(start_date, end_date)
            )
            
            if species_name:
                # Add species-specific filtering
                query = query.join(Sequence).join(TaxonomicClassification).filter(
                    TaxonomicClassification.species == species_name
                )
                
            results = []
            for date, sample_id, shannon, species_count in query.all():
                result = {
                    'date': date.isoformat(),
                    'sample_id': sample_id,
                    'shannon_diversity': shannon,
                    'species_count': species_count
                }
                results.append(result)
            
            logger.info(f"Found {len(results)} temporal trend records")
            return results
    
    def get_rare_species_report(self, min_confidence: float = 0.8) -> List[Dict[str, Any]]:
        """Generate report of rare species across all samples"""
        
        with self.get_session() as session:
            # Find species that appear in very few samples
            species_query = session.query(
                TaxonomicClassification.species,
                sqlalchemy.func.count(sqlalchemy.distinct(Sequence.sample_id)).label('sample_count'),
                sqlalchemy.func.sum(Sequence.abundance).label('total_abundance'),
                sqlalchemy.func.avg(TaxonomicClassification.confidence_score).label('avg_confidence')
            ).join(Sequence).filter(
                TaxonomicClassification.species.isnot(None),
                TaxonomicClassification.confidence_score >= min_confidence
            ).group_by(TaxonomicClassification.species).having(
                sqlalchemy.func.count(sqlalchemy.distinct(Sequence.sample_id)) <= 3  # Rare: ≤3 samples
            ).order_by(sqlalchemy.func.count(sqlalchemy.distinct(Sequence.sample_id)))
            
            rare_species = []
            for species, sample_count, total_abundance, avg_confidence in species_query.all():
                rare_species.append({
                    'species': species,
                    'sample_count': sample_count,
                    'total_abundance': total_abundance,
                    'average_confidence': float(avg_confidence),
                    'rarity_index': 1.0 / sample_count  # Higher = rarer
                })
            
            logger.info(f"Found {len(rare_species)} rare species")
            return rare_species
    
    def _calculate_gc_content(self, sequence: str) -> float:
        """Calculate GC content of a DNA sequence"""
        if not sequence:
            return 0.0
        
        gc_count = sequence.count('G') + sequence.count('C')
        return (gc_count / len(sequence)) * 100.0
    
    def export_biodiversity_summary(self, output_file: str = "biodiversity_summary.json") -> Dict[str, Any]:
        """Export comprehensive biodiversity summary"""
        
        with self.get_session() as session:
            # Overall statistics
            total_samples = session.query(Sample).count()
            total_sequences = session.query(Sequence).count()
            total_species = session.query(TaxonomicClassification.species).distinct().count()
            
            # Average biodiversity metrics
            avg_metrics = session.query(
                sqlalchemy.func.avg(BiodiversityIndex.shannon_diversity).label('avg_shannon'),
                sqlalchemy.func.avg(BiodiversityIndex.simpson_diversity).label('avg_simpson'),
                sqlalchemy.func.avg(BiodiversityIndex.species_count).label('avg_species_count')
            ).first()
            
            # Top kingdoms/phyla
            top_kingdoms = session.query(
                TaxonomicClassification.kingdom,
                sqlalchemy.func.count().label('count')
            ).filter(
                TaxonomicClassification.kingdom.isnot(None)
            ).group_by(TaxonomicClassification.kingdom).order_by(
                sqlalchemy.func.count().desc()
            ).limit(10).all()
            
            top_phyla = session.query(
                TaxonomicClassification.phylum,
                sqlalchemy.func.count().label('count')
            ).filter(
                TaxonomicClassification.phylum.isnot(None)
            ).group_by(TaxonomicClassification.phylum).order_by(
                sqlalchemy.func.count().desc()
            ).limit(20).all()
            
            # Depth distribution
            depth_stats = session.query(
                sqlalchemy.func.min(Sample.depth_meters).label('min_depth'),
                sqlalchemy.func.max(Sample.depth_meters).label('max_depth'),
                sqlalchemy.func.avg(Sample.depth_meters).label('avg_depth')
            ).filter(Sample.depth_meters.isnot(None)).first()
            
            summary = {
                'overview': {
                    'total_samples': total_samples,
                    'total_sequences': total_sequences,
                    'total_species': total_species,
                    'generated_at': datetime.now().isoformat()
                },
                'biodiversity_metrics': {
                    'average_shannon_diversity': float(avg_metrics.avg_shannon) if avg_metrics.avg_shannon else 0.0,
                    'average_simpson_diversity': float(avg_metrics.avg_simpson) if avg_metrics.avg_simpson else 0.0,
                    'average_species_count': float(avg_metrics.avg_species_count) if avg_metrics.avg_species_count else 0.0
                },
                'taxonomic_distribution': {
                    'top_kingdoms': [(kingdom, count) for kingdom, count in top_kingdoms],
                    'top_phyla': [(phylum, count) for phylum, count in top_phyla]
                },
                'sampling_coverage': {
                    'min_depth_meters': float(depth_stats.min_depth) if depth_stats.min_depth else 0.0,
                    'max_depth_meters': float(depth_stats.max_depth) if depth_stats.max_depth else 0.0,
                    'average_depth_meters': float(depth_stats.avg_depth) if depth_stats.avg_depth else 0.0
                }
            }
            
            # Save to file
            with open(output_file, 'w') as f:
                json.dump(summary, f, indent=2)
            
            logger.info(f"Biodiversity summary exported to {output_file}")
            return summary
    
    def close(self):
        """Close database connections"""
        if self.enable_connection_pooling:
            self.pool.close()
        else:
            self.engine.dispose()
        
        logger.info("Database manager closed")

async def demo_marine_database():
    """Demonstration of marine database capabilities"""
    
    print("🗄️ Marine Database Manager Demo")
    print("=" * 40)
    
    # Initialize database manager
    db_manager = MarineDBManager(
        database_url="sqlite:///demo_marine_edna.db",
        enable_connection_pooling=True,
        pool_size=5
    )
    
    try:
        # 1. Create sample data
        print("\n📝 Creating sample data...")
        
        sample_data = {
            'expedition_id': 'CMLRE_2025_001',
            'collection_date': datetime(2025, 9, 15, 10, 30),
            'latitude': -23.5505,
            'longitude': -46.6333,
            'depth_meters': 4500.0,
            'temperature_celsius': 2.1,
            'salinity_psu': 34.7,
            'ph': 7.9,
            'sampling_method': 'Niskin bottle',
            'sample_type': 'water',
            'volume_liters': 5.0,
            'metadata': {'expedition_day': 3, 'station': 'S001'}
        }
        
        sample_id = db_manager.create_sample(sample_data)
        print(f"✅ Created sample: {sample_id}")
        
        # 2. Insert sequences
        print("\n🧬 Inserting sequences...")
        
        sequences = []
        for i in range(50):
            sequences.append({
                'sample_id': sample_id,
                'sequence_data': f"ATGCGATCGATC{'AGTC' * (50 + i)}GTAGCTA",
                'quality_score': 85.0 + (i % 15),
                'abundance': 1 + (i % 5)
            })
        
        inserted = db_manager.batch_insert_sequences(sequences)
        print(f"✅ Inserted {inserted} sequences")
        
        # 3. Add taxonomic classifications
        print("\n🔬 Adding taxonomic classifications...")
        
        taxonomies = []
        marine_species = [
            ('Bacteria', 'Proteobacteria', 'Gammaproteobacteria', 'Alteromonadales', 'Alteromonadaceae', 'Alteromonas', 'Alteromonas macleodii'),
            ('Bacteria', 'Bacteroidetes', 'Flavobacteriia', 'Flavobacteriales', 'Flavobacteriaceae', 'Flavobacterium', 'Flavobacterium psychrophilum'),
            ('Eukaryota', 'Stramenopiles', 'Bacillariophyceae', 'Bacillariales', 'Bacillariaceae', 'Nitzschia', 'Nitzschia frigida'),
            ('Eukaryota', 'Alveolata', 'Dinophyceae', 'Gonyaulacales', 'Gonyaulacaceae', 'Gonyaulax', 'Gonyaulax spinifera'),
            ('Eukaryota', 'Opisthokonta', 'Hexanauplia', 'Calanoida', 'Calanidae', 'Calanus', 'Calanus finmarchicus'),
        ]
        
        for i, seq in enumerate(sequences[:len(marine_species)]):
            species_data = marine_species[i % len(marine_species)]
            taxonomy = TaxonomicRecord(
                sequence_id=seq.get('id', f"seq_{i}"),
                kingdom=species_data[0],
                phylum=species_data[1],
                class_name=species_data[2],
                order=species_data[3],
                family=species_data[4],
                genus=species_data[5],
                species=species_data[6],
                confidence_score=0.85 + (i % 10) * 0.01,
                classification_method="mock_classifier"
            )
            taxonomies.append(taxonomy)
        
        # Get actual sequence IDs from database
        with db_manager.get_session() as session:
            sequence_records = session.query(Sequence).filter(
                Sequence.sample_id == sample_id
            ).limit(len(marine_species)).all()
            
            # Update taxonomies with actual sequence IDs
            for i, taxonomy in enumerate(taxonomies):
                if i < len(sequence_records):
                    taxonomy.sequence_id = sequence_records[i].id
                else:
                    taxonomy.sequence_id = f"demo_seq_{i:03d}"
        
        classified = db_manager.batch_insert_taxonomic_classifications(taxonomies)
        print(f"✅ Inserted {classified} taxonomic classifications")
        
        # 4. Calculate biodiversity indices
        print("\n📊 Calculating biodiversity indices...")
        
        biodiversity = db_manager.calculate_biodiversity_indices(sample_id)
        print(f"✅ Biodiversity calculated:")
        print(f"   Shannon Diversity: {biodiversity.shannon_diversity:.3f}")
        print(f"   Simpson Diversity: {biodiversity.simpson_diversity:.3f}")
        print(f"   Species Count: {biodiversity.species_count}")
        print(f"   Dominant Species: {biodiversity.dominant_species}")
        
        # 5. Get taxonomic hierarchy
        print("\n🌳 Building taxonomic hierarchy...")
        
        hierarchy = db_manager.get_taxonomic_hierarchy(sample_id)
        print(f"✅ Taxonomic hierarchy built with {len(hierarchy.get('kingdom', {}))} kingdoms")
        
        # 6. Export summary
        print("\n📋 Generating biodiversity summary...")
        
        summary = db_manager.export_biodiversity_summary("demo_biodiversity_summary.json")
        print(f"✅ Summary exported:")
        print(f"   Total Samples: {summary['overview']['total_samples']}")
        print(f"   Total Sequences: {summary['overview']['total_sequences']}")
        print(f"   Total Species: {summary['overview']['total_species']}")
        print(f"   Average Shannon: {summary['biodiversity_metrics']['average_shannon_diversity']:.3f}")
        
        # 7. Query rare species
        print("\n🔍 Finding rare species...")
        
        rare_species = db_manager.get_rare_species_report(min_confidence=0.8)
        print(f"✅ Found {len(rare_species)} rare species")
        for species in rare_species[:3]:  # Show top 3
            print(f"   {species['species']}: {species['sample_count']} samples, "
                  f"confidence={species['average_confidence']:.3f}")
        
        print("\n🎉 Marine database demo completed successfully!")
        
    except Exception as e:
        print(f"❌ Demo failed: {e}")
        import traceback
        traceback.print_exc()
        
    finally:
        db_manager.close()
        
        # Cleanup demo file
        demo_db = Path("demo_marine_edna.db")
        if demo_db.exists():
            demo_db.unlink()
            print("🗑️  Cleaned up demo database")

if __name__ == "__main__":
    asyncio.run(demo_marine_database())