#!/usr/bin/env python3
"""
ES2CSV - Elasticsearch to CSV converter
Export ES documents to CSV format
"""
import os
import sys
import json
import csv
import requests
from typing import Optional, List, Dict, Any
from datetime import datetime

class ES2CSV:
    def __init__(self, host: str = "http://localhost:9200", user: Optional[str] = None, password: Optional[str] = None):
        self.host = host.rstrip('/')
        self.auth = (user, password) if user else None
    
    def scroll_search(self, index: str, query: Dict = None, size: int = 1000) -> List[Dict]:
        query = query or {"query": {"match_all": {}}}
        scroll_id = None
        results = []
        
        # Initial search
        url = f"{self.host}/{index}/_search?scroll=5m"
        response = requests.post(url, json={"query": query, "size": size}, auth=self.auth)
        data = response.json()
        
        hits = data.get('hits', {}).get('hits', [])
        results.extend([h['_source'] for h in hits])
        scroll_id = data.get('_scroll_id')
        
        # Scroll
        while hits:
            response = requests.post(
                f"{self.host}/_search/scroll",
                json={"scroll": "5m", "scroll_id": scroll_id},
                auth=self.auth
            )
            data = response.json()
            hits = data.get('hits', {}).get('hits', [])
            results.extend([h['_source'] for h in hits])
            scroll_id = data.get('_scroll_id')
        
        return results
    
    def export(self, index: str, output: str, query: Dict = None, fields: Optional[List[str]] = None):
        print(f"Exporting {index} to {output}...")
        
        documents = self.scroll_search(index, query)
        print(f"Found {len(documents)} documents")
        
        if not documents:
            return
        
        # Get all unique keys
        if not fields:
            fields = set()
            for doc in documents:
                fields.update(doc.keys())
            fields = sorted(fields)
        
        # Write CSV
        with open(output, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=fields, extrasaction='ignore')
            writer.writeheader()
            writer.writerows(documents)
        
        print(f"Exported {len(documents)} documents to {output}")
    
    def export_aggregations(self, index: str, aggs: Dict, output: str):
        url = f"{self.host}/{index}/_search"
        response = requests.post(url, json={"size": 0, "aggs": aggs}, auth=self.auth)
        data = response.json()
        
        with open(output, 'w') as f:
            json.dump(data.get('aggregations', {}), f, indent=2)
        
        print(f"Aggregations exported to {output}")

def main():
    import argparse
    parser = argparse.ArgumentParser(description='ES to CSV exporter')
    parser.add_argument('index', help='Elasticsearch index')
    parser.add_argument('output', help='Output CSV file')
    parser.add_argument('--host', default=os.getenv('ES_HOST', 'http://localhost:9200'))
    parser.add_argument('--user', default=os.getenv('ES_USER'))
    parser.add_argument('--password', default=os.getenv('ES_PASSWORD'))
    parser.add_argument('--query', help='Query JSON file')
    args = parser.parse_args()
    
    query = None
    if args.query:
        with open(args.query) as f:
            query = json.load(f)
    
    es = ES2CSV(args.host, args.user, args.password)
    es.export(args.index, args.output, query)

if __name__ == "__main__":
    main()
