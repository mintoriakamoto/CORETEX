# Copyright © 2026 Jonathan Cook. All rights reserved.
# CORETEX Decision Compiler - Patent Pending

"""Flask REST API for decision compiler deployment.

Provides HTTP endpoints for:
- Model compilation from training data
- Batch inference via compiled kernels
- Performance benchmarking
- Model introspection
"""

import json
import logging
from typing import Dict, List, Any, Optional
import numpy as np
from flask import Flask, request, jsonify
from functools import wraps

from .decision_compiler import DecisionCompiler
from .triton_kernel import TritonKernel, TritonVerification

logger = logging.getLogger(__name__)


class CompilerAPI:
    """Flask application wrapper for decision compiler."""

    def __init__(self, debug: bool = False):
        """Initialize API server.

        Args:
            debug: Enable debug logging
        """
        self.app = Flask(__name__)
        self.compiler: Optional[DecisionCompiler] = None
        self.triton_kernel: Optional[TritonKernel] = None
        self.model_stats: Dict[str, Any] = {}

        if debug:
            self.app.config['DEBUG'] = True
            logging.basicConfig(level=logging.DEBUG)

        self._register_routes()

    def _register_routes(self):
        """Register API endpoints."""

        @self.app.route('/health', methods=['GET'])
        def health():
            """Health check endpoint."""
            return jsonify({
                "status": "ok",
                "model_loaded": self.compiler is not None,
            })

        @self.app.route('/api/v1/compile', methods=['POST'])
        def compile_model():
            """Compile decision kernel from training data.

            Request JSON:
            {
                "training_data": [[f1, f2, ...], ...],  # n_samples x n_features
                "labels": [y1, y2, ...],                # n_samples
                "max_depth": 8,
                "feature_budget": 16
            }

            Returns:
            {
                "success": true,
                "model_stats": {
                    "n_features": int,
                    "n_selected": int,
                    "n_boundaries": int,
                    "n_lut_entries": int,
                    "l1_bytes": int
                }
            }
            """
            try:
                data = request.get_json()

                # Parse training data
                X = np.array(data.get('training_data'), dtype=np.float64)
                y = np.array(data.get('labels'), dtype=np.int32)

                # Create and fit compiler
                self.compiler = DecisionCompiler(
                    max_depth=data.get('max_depth', 8),
                    feature_budget=data.get('feature_budget', 16)
                )
                self.compiler.fit(X, y)

                # Create Triton kernel
                self.triton_kernel = TritonKernel()

                # Store stats
                self.model_stats = {
                    "n_features": X.shape[1],
                    "n_selected": len(self.compiler.selected_features),
                    "n_boundaries": len(self.compiler.boundaries),
                    "n_lut_entries": len(self.compiler.lut_entries),
                    "l1_bytes": self.compiler._estimate_l1_bytes(),
                    "compiled_at": str(np.datetime64('now')),
                }

                logger.info(f"Compiled model: {self.model_stats}")

                return jsonify({
                    "success": True,
                    "model_stats": self.model_stats,
                })

            except Exception as e:
                logger.error(f"Compilation failed: {e}")
                return jsonify({
                    "success": False,
                    "error": str(e),
                }), 400

        @self.app.route('/api/v1/predict', methods=['POST'])
        def predict():
            """Make predictions using compiled model.

            Request JSON:
            {
                "features": [[f1, f2, ...], ...],  # n_samples x n_features
                "use_gpu": true
            }

            Returns:
            {
                "success": true,
                "predictions": [y1, y2, ...],
                "latency_ms": float,
                "throughput": float
            }
            """
            if not self.compiler:
                return jsonify({
                    "success": False,
                    "error": "No model loaded. Call /api/v1/compile first.",
                }), 400

            try:
                import time

                data = request.get_json()
                features = np.array(data.get('features'), dtype=np.float64)
                use_gpu = data.get('use_gpu', False)

                # Measure latency
                start = time.perf_counter()

                if use_gpu and self.triton_kernel:
                    try:
                        kernel = self.triton_kernel.create_kernel(
                            features.shape[1],
                            self.compiler.boundaries
                        )
                        predictions = self.triton_kernel.evaluate(
                            kernel, features, self.compiler.boundaries
                        )
                    except Exception as e:
                        logger.warning(f"GPU inference failed, falling back to CPU: {e}")
                        predictions = self.compiler.predict(features, use_lut=False)
                else:
                    predictions = self.compiler.predict(features, use_lut=False)

                elapsed = time.perf_counter() - start
                latency_ms = elapsed * 1000
                throughput = len(features) / elapsed if elapsed > 0 else 0

                return jsonify({
                    "success": True,
                    "predictions": predictions.tolist(),
                    "latency_ms": latency_ms,
                    "throughput": throughput,
                    "n_samples": len(predictions),
                })

            except Exception as e:
                logger.error(f"Prediction failed: {e}")
                return jsonify({
                    "success": False,
                    "error": str(e),
                }), 400

        @self.app.route('/api/v1/benchmark', methods=['POST'])
        def benchmark():
            """Benchmark compiled model performance.

            Request JSON:
            {
                "n_samples": 10000,
                "n_features": 16,
                "n_runs": 100
            }

            Returns:
            {
                "success": true,
                "cpu_latency_ms": float,
                "cpu_throughput": float,
                "gpu_latency_ms": float,
                "gpu_throughput": float,
                "speedup": float
            }
            """
            if not self.compiler:
                return jsonify({
                    "success": False,
                    "error": "No model loaded.",
                }), 400

            try:
                import time

                data = request.get_json()
                n_samples = data.get('n_samples', 10000)
                n_runs = data.get('n_runs', 100)

                # Generate synthetic test data
                n_features = len(self.compiler.selected_features)
                test_features = np.random.randn(n_samples, n_features).astype(np.float64)

                # CPU benchmark
                cpu_times = []
                for _ in range(n_runs):
                    start = time.perf_counter()
                    self.compiler.predict(test_features, use_lut=False)
                    cpu_times.append(time.perf_counter() - start)

                cpu_latency = np.mean(cpu_times) * 1000
                cpu_throughput = n_samples / np.mean(cpu_times)

                # GPU benchmark
                gpu_latency = 0.0
                gpu_throughput = 0.0
                speedup = 1.0

                if self.triton_kernel:
                    try:
                        kernel = self.triton_kernel.create_kernel(
                            test_features.shape[1],
                            self.compiler.boundaries
                        )

                        gpu_times = []
                        for _ in range(n_runs):
                            start = time.perf_counter()
                            self.triton_kernel.evaluate(
                                kernel, test_features, self.compiler.boundaries
                            )
                            gpu_times.append(time.perf_counter() - start)

                        gpu_latency = np.mean(gpu_times) * 1000
                        gpu_throughput = n_samples / np.mean(gpu_times)
                        speedup = cpu_throughput / gpu_throughput if gpu_throughput > 0 else 1.0

                    except Exception as e:
                        logger.warning(f"GPU benchmark failed: {e}")

                return jsonify({
                    "success": True,
                    "cpu_latency_ms": cpu_latency,
                    "cpu_throughput": cpu_throughput,
                    "gpu_latency_ms": gpu_latency,
                    "gpu_throughput": gpu_throughput,
                    "speedup": speedup,
                    "n_runs": n_runs,
                })

            except Exception as e:
                logger.error(f"Benchmark failed: {e}")
                return jsonify({
                    "success": False,
                    "error": str(e),
                }), 400

        @self.app.route('/api/v1/verify', methods=['POST'])
        def verify():
            """Verify bit-exact CPU/GPU parity.

            Request JSON:
            {
                "test_features": [[f1, f2, ...], ...],
                "test_labels": [y1, y2, ...]
            }

            Returns:
            {
                "success": true,
                "parity_exact": bool,
                "error_rate": float,
                "accuracy_cpu": float,
                "accuracy_gpu": float
            }
            """
            if not self.compiler:
                return jsonify({
                    "success": False,
                    "error": "No model loaded.",
                }), 400

            try:
                data = request.get_json()
                test_features = np.array(data.get('test_features'), dtype=np.float64)
                test_labels = np.array(data.get('test_labels'), dtype=np.int32)

                # Run verification
                results = TritonVerification.cross_platform_test(
                    self.compiler, test_features, test_labels
                )

                return jsonify({
                    "success": True,
                    "parity_exact": results["parity_exact"],
                    "error_rate": results["error_rate"],
                    "accuracy_cpu": results["accuracy_cpu"],
                    "accuracy_gpu": results["accuracy_gpu"],
                })

            except Exception as e:
                logger.error(f"Verification failed: {e}")
                return jsonify({
                    "success": False,
                    "error": str(e),
                }), 400

        @self.app.route('/api/v1/model', methods=['GET'])
        def get_model_info():
            """Get compiled model information."""
            if not self.compiler:
                return jsonify({
                    "success": False,
                    "error": "No model loaded.",
                }), 400

            return jsonify({
                "success": True,
                "model_stats": self.model_stats,
            })

    def run(self, host: str = '0.0.0.0', port: int = 5000):
        """Start Flask server.

        Args:
            host: Server host
            port: Server port
        """
        logger.info(f"Starting API server on {host}:{port}")
        self.app.run(host=host, port=port, threaded=True)


def create_app(debug: bool = False) -> Flask:
    """Create Flask application for WSGI servers.

    Usage with gunicorn:
        gunicorn -w 4 -b 0.0.0.0:5000 "compiler.rest_api:create_app()"

    Args:
        debug: Enable debug mode

    Returns:
        Flask application instance
    """
    api = CompilerAPI(debug=debug)
    return api.app
