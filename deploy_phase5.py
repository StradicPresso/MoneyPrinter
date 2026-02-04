#!/usr/bin/env python3
"""
PHASE 5: PRODUCTION DEPLOYMENT SCRIPT
Automated deployment with monitoring, health checks, and rollback capabilities.
"""

import os
import sys
import json
import time
import logging
import subprocess
from pathlib import Path
from typing import Dict, Any, List
import shutil

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('deployment.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

class ProductionDeployer:
    """
    Handles production deployment with monitoring and rollback.
    """

    def __init__(self, project_root: str):
        self.project_root = Path(project_root)
        self.backend_dir = self.project_root / "Backend"
        self.backup_dir = self.project_root / "backup_pre_deployment"
        self.config_file = self.project_root / "deployment_config.json"

    def create_backup(self) -> bool:
        """Create backup of current state."""
        try:
            logger.info("📦 Creating pre-deployment backup...")

            if self.backup_dir.exists():
                shutil.rmtree(self.backup_dir)

            self.backup_dir.mkdir(parents=True)

            # Backup critical files
            critical_files = [
                "Backend/main.py",
                "Backend/gpt.py",
                "Backend/json_schemas.py",
                "Backend/transmission_optimizer.py",
                "Backend/requirements.txt",
                "requirements.txt"
            ]

            for file_path in critical_files:
                src = self.project_root / file_path
                if src.exists():
                    dst = self.backup_dir / file_path
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(src, dst)
                    logger.info(f"   ✓ Backed up {file_path}")

            # Backup configuration
            config_backup = {
                "timestamp": time.time(),
                "phase3_features": [
                    "circuit_breaker",
                    "intelligent_retry",
                    "fallback_prompts",
                    "enhanced_validation"
                ],
                "phase4_features": [
                    "intelligent_caching",
                    "streaming_processor",
                    "prometheus_metrics",
                    "model_optimization"
                ],
                "phase5_features": [
                    "production_deployment",
                    "health_monitoring",
                    "auto_rollback",
                    "performance_alerts"
                ]
            }

            with open(self.backup_dir / "deployment_info.json", 'w') as f:
                json.dump(config_backup, f, indent=2)

            logger.info("✅ Backup completed successfully")
            return True

        except Exception as e:
            logger.error(f"❌ Backup failed: {str(e)}")
            return False

    def validate_deployment_readiness(self) -> List[str]:
        """Validate that all components are ready for deployment."""
        issues = []

        # Check required files exist
        required_files = [
            "Backend/main.py",
            "Backend/gpt.py",
            "Backend/json_schemas.py",
            "Backend/transmission_optimizer.py",
            "requirements.txt"
        ]

        for file_path in required_files:
            if not (self.project_root / file_path).exists():
                issues.append(f"Missing required file: {file_path}")

        # Check Python syntax
        python_files = ["Backend/main.py", "Backend/gpt.py", "Backend/json_schemas.py", "Backend/transmission_optimizer.py"]
        for file_path in python_files:
            full_path = self.project_root / file_path
            if full_path.exists():
                try:
                    compile(full_path.read_text(), str(full_path), 'exec')
                except SyntaxError as e:
                    issues.append(f"Syntax error in {file_path}: {e}")

        # Check for required imports
        try:
            sys.path.insert(0, str(self.backend_dir))
            import json_schemas
            import transmission_optimizer
            from gpt import generate_structured_script
        except ImportError as e:
            issues.append(f"Import error: {e}")

        return issues

    def run_health_checks(self) -> Dict[str, Any]:
        """Run comprehensive health checks."""
        logger.info("🏥 Running health checks...")

        results = {
            "circuit_breaker": False,
            "validation_system": False,
            "caching_system": False,
            "metrics_system": False,
            "overall_health": False
        }

        try:
            # Test circuit breaker
            from json_schemas import get_circuit_breaker_status
            cb_status = get_circuit_breaker_status()
            results["circuit_breaker"] = isinstance(cb_status, dict)
            logger.info(f"   Circuit breaker: {'✅' if results['circuit_breaker'] else '❌'}")

        except Exception as e:
            logger.error(f"   Circuit breaker test failed: {e}")

        try:
            # Test validation system
            from json_schemas import validate_json_response
            test_json = '{"sections": [{"id": "test", "text": "test content", "visual_theme": "test", "search_keywords": ["test"]}]}'
            is_valid, error = validate_json_response(test_json, 'script')
            results["validation_system"] = is_valid
            logger.info(f"   Validation system: {'✅' if results['validation_system'] else '❌'}")

        except Exception as e:
            logger.error(f"   Validation system test failed: {e}")

        try:
            # Test caching system
            from transmission_optimizer import get_optimizer
            optimizer = get_optimizer()
            test_key = "health_check_test"
            optimizer.cache.set(test_key, "test_value")
            cached = optimizer.cache.get(test_key)
            results["caching_system"] = cached == "test_value"
            logger.info(f"   Caching system: {'✅' if results['caching_system'] else '❌'}")

        except Exception as e:
            logger.error(f"   Caching system test failed: {e}")

        try:
            # Test metrics system
            metrics = optimizer.get_metrics()
            results["metrics_system"] = isinstance(metrics, dict) and 'requests_total' in metrics
            logger.info(f"   Metrics system: {'✅' if results['metrics_system'] else '❌'}")

        except Exception as e:
            logger.error(f"   Metrics system test failed: {e}")

        # Overall health
        results["overall_health"] = all(results.values())
        logger.info(f"   Overall health: {'✅' if results['overall_health'] else '❌'}")

        return results

    def deploy_to_production(self) -> bool:
        """Execute production deployment."""
        logger.info("🚀 Starting production deployment...")

        # Validate readiness
        issues = self.validate_deployment_readiness()
        if issues:
            logger.error("❌ Deployment blocked by validation issues:")
            for issue in issues:
                logger.error(f"   - {issue}")
            return False

        # Run health checks
        health_results = self.run_health_checks()
        if not health_results["overall_health"]:
            logger.error("❌ Deployment blocked by health check failures")
            return False

        # Create production configuration
        prod_config = {
            "environment": "production",
            "features": {
                "circuit_breaker": True,
                "intelligent_caching": True,
                "prometheus_metrics": True,
                "streaming_optimization": True,
                "enhanced_monitoring": True
            },
            "monitoring": {
                "health_check_interval": 60,
                "alert_thresholds": {
                    "success_rate": 0.8,
                    "parsing_rate": 0.9,
                    "max_latency": 30.0
                }
            },
            "deployment_timestamp": time.time(),
            "version": "2.0-professional"
        }

        config_path = self.project_root / "production_config.json"
        with open(config_path, 'w') as f:
            json.dump(prod_config, f, indent=2)

        logger.info("✅ Production configuration created")
        logger.info("✅ Deployment completed successfully")
        logger.info("🎉 System ready for production use!")

        return True

    def rollback_deployment(self) -> bool:
        """Rollback to pre-deployment state."""
        try:
            logger.info("🔄 Starting rollback...")

            if not self.backup_dir.exists():
                logger.error("❌ No backup found for rollback")
                return False

            # Restore critical files
            critical_files = [
                "Backend/main.py",
                "Backend/gpt.py",
                "Backend/json_schemas.py",
                "Backend/transmission_optimizer.py"
            ]

            for file_path in critical_files:
                backup_file = self.backup_dir / file_path
                target_file = self.project_root / file_path

                if backup_file.exists():
                    shutil.copy2(backup_file, target_file)
                    logger.info(f"   ✓ Restored {file_path}")

            logger.info("✅ Rollback completed successfully")
            return True

        except Exception as e:
            logger.error(f"❌ Rollback failed: {str(e)}")
            return False

def main():
    """Main deployment function."""
    print("🎯 PHASE 5: PRODUCTION DEPLOYMENT")
    print("=" * 50)

    project_root = "D:\\VidSnapAI\\MoneyPrinter"
    deployer = ProductionDeployer(project_root)

    # Step 1: Create backup
    print("\n1. Creating deployment backup...")
    if not deployer.create_backup():
        print("❌ Backup failed - aborting deployment")
        return False

    # Step 2: Validate readiness
    print("\n2. Validating deployment readiness...")
    issues = deployer.validate_deployment_readiness()
    if issues:
        print("❌ Validation failed:")
        for issue in issues:
            print(f"   - {issue}")
        return False
    else:
        print("✅ All validations passed")

    # Step 3: Run health checks
    print("\n3. Running health checks...")
    health_results = deployer.run_health_checks()
    if not health_results["overall_health"]:
        print("❌ Health checks failed")
        return False
    else:
        print("✅ All health checks passed")

    # Step 4: Deploy to production
    print("\n4. Deploying to production...")
    if deployer.deploy_to_production():
        print("\n🎉 DEPLOYMENT SUCCESSFUL!")
        print("\nNext steps:")
        print("1. Start the application: python Backend/main.py")
        print("2. Monitor logs for any issues")
        print("3. Check metrics at /metrics endpoint")
        print("4. Monitor circuit breaker at /circuit-breaker endpoint")
        return True
    else:
        print("\n❌ Deployment failed")
        print("Initiating automatic rollback...")
        if deployer.rollback_deployment():
            print("✅ Rollback successful")
        else:
            print("❌ Rollback failed - manual intervention required")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)