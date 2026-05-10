# scripts/collect_recipes.py
import os
import subprocess
import json
import re
from pathlib import Path

class RecipeCollector:
    """Collect and parse BitBake recipes from layers"""
    
    def __init__(self, output_dir="data/raw/recipes"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # Popular layers to clone
        self.layers = {
            'meta-openembedded': 'https://github.com/openembedded/meta-openembedded.git',
            'poky': 'https://github.com/yoctoproject/poky.git',
            'meta-raspberrypi': 'https://github.com/agherzan/meta-raspberrypi.git'
        }
        self.recipes = []

    def clone_layer(self, name, url):
        """Clone a layer repository"""
        layer_dir = self.output_dir / name
        if layer_dir.exists():
            print(f"Layer {name} already exists, skipping clone.")
            return layer_dir
            
        print(f"Cloning {name} (this might take a minute)...")
        try:
            # Shallow clone to save time and disk space
            subprocess.run(
                ['git', 'clone', '--depth', '1', url, str(layer_dir)],
                check=True,
                capture_output=True
            )
            print(f"Successfully cloned {name}")
            return layer_dir
        except subprocess.CalledProcessError as e:
            print(f"Failed to clone {name}: {e}")
            return None

    def extract_variable(self, content, var_name):
        """Extract single-value variable using Regex"""
        pattern = rf'^\s*{var_name}\s*[?+:]?=\s*["\'](.*?)["\']'
        match = re.search(pattern, content, re.MULTILINE)
        return match.group(1).strip() if match else "unknown"

    def parse_recipe(self, recipe_path, layer_name):
        """Parse a single recipe file"""
        try:
            with open(recipe_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
                
            metadata = {
                'path': str(recipe_path),
                'filename': recipe_path.name,
                'layer': layer_name,
                'summary': self.extract_variable(content, 'SUMMARY'),
                'description': self.extract_variable(content, 'DESCRIPTION'),
                'license': self.extract_variable(content, 'LICENSE'),
                'depends': self.extract_variable(content, 'DEPENDS'),
                'rdepends': self.extract_variable(content, 'RDEPENDS')
            }
            
            return {
                'content': content,
                'metadata': metadata
            }
        except Exception as e:
            print(f"Error parsing {recipe_path}: {e}")
            return None

    def collect_from_layer(self, layer_dir):
        """Collect all recipes from a layer"""
        if not layer_dir or not layer_dir.exists():
            return
            
        layer_name = layer_dir.name
        print(f"Scanning recipes in {layer_name}...")
        
        # Find all .bb and .bbappend files recursively
        for ext in ['**/*.bb', '**/*.bbappend']:
            for recipe_path in layer_dir.rglob(ext):
                recipe_data = self.parse_recipe(recipe_path, layer_name)
                if recipe_data:
                    self.recipes.append(recipe_data)

    def save_results(self):
        """Save collected recipes"""
        output_file = self.output_dir / "recipes.json"
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(self.recipes, f, indent=2, ensure_ascii=False)
        print(f"\nSaved {len(self.recipes)} recipes to {output_file}")

    def run(self):
        """Run the collector"""
        # Step 1: Clone all layers
        layer_dirs = []
        for name, url in self.layers.items():
            layer_dir = self.clone_layer(name, url)
            if layer_dir:
                layer_dirs.append(layer_dir)
                
        # Step 2: Extract recipes from all cloned layers
        for layer_dir in layer_dirs:
            self.collect_from_layer(layer_dir)
            
        # Step 3: Save to JSON
        self.save_results()

if __name__ == "__main__":
    collector = RecipeCollector()
    collector.run()