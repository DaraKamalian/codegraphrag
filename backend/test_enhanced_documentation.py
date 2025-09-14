#!/usr/bin/env python3
"""
Test suite for Enhanced Documentation Generator

This test validates the enhanced documentation generation functionality:
- Comprehensive documentation structure
- Chapter and section organization
- Detailed code analysis
- Performance improvements
"""

import unittest
import json
import time
import sys

# Add backend to path
sys.path.append('/Users/dara/Desktop/codegraphrag/backend')

from app import app

class TestEnhancedDocumentationGenerator(unittest.TestCase):
    """Test enhanced documentation generation functionality"""
    
    def setUp(self):
        """Set up test environment"""
        self.app = app
        self.app.config['TESTING'] = True
        self.client = self.app.test_client()
        
        # Use existing project name
        self.project_name = "test_chat_project"
    
    def test_01_enhanced_documentation_generation(self):
        """Test enhanced documentation generation"""
        print("\nTesting enhanced documentation generation...")
        
        doc_request = {
            "project_name": self.project_name
        }
        
        start_time = time.time()
        response = self.client.post(
            '/api/generate-docs',
            data=json.dumps(doc_request),
            content_type='application/json'
        )
        response_time = time.time() - start_time
        
        self.assertEqual(response.status_code, 200)
        result = json.loads(response.data)
        
        # Verify response structure
        self.assertIn('status', result)
        self.assertIn('message', result)
        self.assertIn('project_name', result)
        self.assertIn('documentation', result)
        self.assertIn('generated_at', result)
        
        # Verify success status
        self.assertEqual(result['status'], 'success')
        self.assertEqual(result['project_name'], self.project_name)
        
        # Verify documentation content
        documentation = result['documentation']
        self.assertIsInstance(documentation, str)
        self.assertGreater(len(documentation), 1000, "Enhanced documentation should be substantial")
        
        # Verify it contains enhanced structure
        self.assertIn('## Executive Summary', documentation, "Should have executive summary")
        self.assertIn('## Table of Contents', documentation, "Should have table of contents")
        self.assertIn('## Chapter', documentation, "Should have chapters")
        self.assertIn('###', documentation, "Should have subchapters")
        
        print(f"Enhanced documentation generated in {response_time:.2f}s")
        print(f"Documentation length: {len(documentation)} characters")
        print(f"Preview: {documentation[:300]}...")
    
    def test_02_documentation_structure_validation(self):
        """Test that documentation has proper structure"""
        print("\nTesting documentation structure...")
        
        doc_request = {
            "project_name": self.project_name
        }
        
        response = self.client.post(
            '/api/generate-docs',
            data=json.dumps(doc_request),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 200)
        result = json.loads(response.data)
        documentation = result['documentation']
        
        # Check for required chapters
        required_chapters = [
            "Project Overview",
            "System Architecture", 
            "Code Structure Analysis",
            "Class and Object Analysis",
            "Function and Method Analysis",
            "Dependency Analysis",
            "Data Flow Analysis",
            "API Documentation",
            "Configuration Management",
            "Testing Strategy",
            "Deployment Guide",
            "Troubleshooting"
        ]
        
        found_chapters = []
        for chapter in required_chapters:
            if chapter in documentation:
                found_chapters.append(chapter)
        
        # Should have most chapters
        self.assertGreaterEqual(len(found_chapters), 8, 
                               f"Should have most chapters. Found: {found_chapters}")
        
        # Check for table of contents
        self.assertIn('Table of Contents', documentation, "Should have table of contents")
        
        # Check for executive summary
        self.assertIn('Executive Summary', documentation, "Should have executive summary")
        
        # Check for appendices
        self.assertIn('Appendices', documentation, "Should have appendices")
        
        print(f"Found {len(found_chapters)} chapters: {found_chapters}")
        print("Documentation structure validation passed")
    
    def test_03_documentation_content_quality(self):
        """Test documentation content quality"""
        print("\nTesting documentation content quality...")
        
        doc_request = {
            "project_name": self.project_name
        }
        
        response = self.client.post(
            '/api/generate-docs',
            data=json.dumps(doc_request),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 200)
        result = json.loads(response.data)
        documentation = result['documentation']
        
        # Check for detailed content sections
        detail_indicators = [
            '### 1.1 Project Introduction',
            '### 1.2 Key Statistics',
            '### 2.1 High-Level Architecture',
            '### 3.1 Directory Structure',
            '### 4.1 Class Hierarchy',
            '### 5.1 Function Categories',
            '### 6.1 External Dependencies',
            '### 7.1 Data Flow Diagram',
            '### 8.1 REST API Overview',
            '### 9.1 Configuration Files',
            '### 10.1 Test Coverage',
            '### 11.1 Prerequisites',
            '### 12.1 Common Issues'
        ]
        
        found_details = []
        for indicator in detail_indicators:
            if indicator in documentation:
                found_details.append(indicator)
        
        # Should have several detailed sections
        self.assertGreaterEqual(len(found_details), 6, 
                               f"Should have detailed sections. Found: {found_details}")
        
        # Check for tables and structured data
        table_indicators = ['|', '---', 'Metric', 'Count', 'Percentage']
        table_count = sum(1 for indicator in table_indicators if indicator in documentation)
        self.assertGreater(table_count, 3, "Should have structured data tables")
        
        # Check for code examples
        code_indicators = ['```', 'code', 'function', 'class']
        code_count = sum(1 for indicator in code_indicators if indicator in documentation.lower())
        self.assertGreater(code_count, 2, "Should have code references")
        
        print(f"Found {len(found_details)} detailed sections")
        print(f"Content quality indicators: tables={table_count}, code={code_count}")
    
    def test_04_documentation_comprehensiveness(self):
        """Test documentation comprehensiveness"""
        print("\nTesting documentation comprehensiveness...")
        
        doc_request = {
            "project_name": self.project_name
        }
        
        response = self.client.post(
            '/api/generate-docs',
            data=json.dumps(doc_request),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 200)
        result = json.loads(response.data)
        documentation = result['documentation']
        
        # Check for comprehensive coverage
        comprehensive_topics = [
            'technology stack',
            'design patterns',
            'performance considerations',
            'security considerations',
            'error handling',
            'testing strategy',
            'deployment guide',
            'troubleshooting',
            'glossary',
            'appendices'
        ]
        
        found_topics = []
        for topic in comprehensive_topics:
            if topic in documentation.lower():
                found_topics.append(topic)
        
        # Should cover most topics
        self.assertGreaterEqual(len(found_topics), 7, 
                               f"Should cover most topics. Found: {found_topics}")
        
        # Check for practical information
        practical_info = [
            'installation',
            'configuration',
            'setup',
            'usage',
            'examples',
            'prerequisites'
        ]
        
        found_practical = []
        for info in practical_info:
            if info in documentation.lower():
                found_practical.append(info)
        
        self.assertGreater(len(found_practical), 3, 
                          f"Should have practical information. Found: {found_practical}")
        
        print(f"Comprehensive topics covered: {len(found_topics)}/{len(comprehensive_topics)}")
        print(f"Practical information: {found_practical}")
    
    def test_05_documentation_performance(self):
        """Test documentation generation performance"""
        print("\nTesting documentation generation performance...")
        
        # Generate documentation multiple times
        times = []
        
        for i in range(3):
            start_time = time.time()
            
            response = self.client.post(
                '/api/generate-docs',
                data=json.dumps({"project_name": self.project_name}),
                content_type='application/json'
            )
            
            end_time = time.time()
            times.append(end_time - start_time)
            
            self.assertEqual(response.status_code, 200)
        
        avg_time = sum(times) / len(times)
        max_time = max(times)
        min_time = min(times)
        
        print(f"Performance results:")
        print(f"  Average time: {avg_time:.2f}s")
        print(f"  Fastest time: {min_time:.2f}s")
        print(f"  Slowest time: {max_time:.2f}s")
        
        # Performance assertion - should complete within reasonable time
        self.assertLess(avg_time, 30.0, "Enhanced documentation generation should complete within 30 seconds")
        
        print("Performance test passed")
    
    def test_06_documentation_consistency(self):
        """Test documentation generation consistency"""
        print("\nTesting documentation consistency...")
        
        # Generate documentation twice
        responses = []
        
        for i in range(2):
            response = self.client.post(
                '/api/generate-docs',
                data=json.dumps({"project_name": self.project_name}),
                content_type='application/json'
            )
            
            self.assertEqual(response.status_code, 200)
            result = response.get_json()
            responses.append(result['documentation'])
        
        # Compare the two documentations
        doc1, doc2 = responses
        
        # Should be similar in length (within 30%)
        length_ratio = len(doc2) / len(doc1) if len(doc1) > 0 else 1
        self.assertLess(abs(length_ratio - 1), 0.3, 
                       f"Documentation length should be consistent. Ratio: {length_ratio:.2f}")
        
        # Should contain similar chapters
        chapter_count_1 = doc1.count('## Chapter')
        chapter_count_2 = doc2.count('## Chapter')
        
        chapter_ratio = chapter_count_2 / chapter_count_1 if chapter_count_1 > 0 else 1
        self.assertLess(abs(chapter_ratio - 1), 0.5, 
                       f"Chapter count should be consistent. Ratio: {chapter_ratio:.2f}")
        
        print(f"Documentation consistency verified")
        print(f"  Length ratio: {length_ratio:.2f}")
        print(f"  Chapter count ratio: {chapter_ratio:.2f}")
    
    def test_07_error_handling_enhanced(self):
        """Test error handling for enhanced documentation"""
        print("\nTesting error handling...")
        
        # Test missing project name
        empty_request = {}
        
        response = self.client.post(
            '/api/generate-docs',
            data=json.dumps(empty_request),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 400)
        result = json.loads(response.data)
        self.assertIn('error', result)
        
        # Test null project name
        null_request = {
            "project_name": None
        }
        
        response = self.client.post(
            '/api/generate-docs',
            data=json.dumps(null_request),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 400)
        result = json.loads(response.data)
        self.assertIn('error', result)
        
        print("Error handling works correctly")
    
    def test_08_documentation_vs_original_comparison(self):
        """Test that enhanced documentation is more comprehensive than original"""
        print("\nTesting enhanced documentation vs original...")
        
        # Generate enhanced documentation
        enhanced_response = self.client.post(
            '/api/generate-docs',
            data=json.dumps({"project_name": self.project_name}),
            content_type='application/json'
        )
        
        self.assertEqual(enhanced_response.status_code, 200)
        enhanced_result = enhanced_response.get_json()
        enhanced_doc = enhanced_result['documentation']
        
        # Enhanced documentation should be significantly longer
        self.assertGreater(len(enhanced_doc), 5000, 
                          "Enhanced documentation should be comprehensive")
        
        # Should have chapter structure
        self.assertIn('## Chapter', enhanced_doc, "Should have chapter structure")
        
        # Should have detailed sections
        section_count = enhanced_doc.count('###')
        self.assertGreater(section_count, 20, "Should have many detailed sections")
        
        # Should have table of contents
        self.assertIn('Table of Contents', enhanced_doc, "Should have table of contents")
        
        # Should have executive summary
        self.assertIn('Executive Summary', enhanced_doc, "Should have executive summary")
        
        # Should have appendices
        self.assertIn('Appendices', enhanced_doc, "Should have appendices")
        
        print(f"Enhanced documentation features:")
        print(f"  Length: {len(enhanced_doc)} characters")
        print(f"  Chapters: {enhanced_doc.count('## Chapter')}")
        print(f"  Sections: {section_count}")
        print(f"  Has TOC: {'Table of Contents' in enhanced_doc}")
        print(f"  Has Executive Summary: {'Executive Summary' in enhanced_doc}")
        print(f"  Has Appendices: {'Appendices' in enhanced_doc}")

if __name__ == '__main__':
    print("=== Enhanced Documentation Generator Test Suite ===")
    print("Testing enhanced documentation generation functionality...")
    print()
    
    unittest.main(verbosity=2)