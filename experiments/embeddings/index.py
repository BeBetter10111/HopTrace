"""In-memory Qdrant worker. Its pipe carries vectors and identifiers only."""

import json
import os
import sys
from pathlib import Path


def serve():
    if sys.platform == 'linux':
        os.sched_setaffinity(0, {3})
        sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'private/embeddings/linux'))
        import resource

        def peak_memory():
            return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024
    else:
        import psutil

        process = psutil.Process()
        process.cpu_affinity([3])
        sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'private/embeddings/packages'))

        def peak_memory():
            return process.memory_info().peak_wset
    os.environ['OPENBLAS_NUM_THREADS'] = '1'
    from qdrant_client import QdrantClient, models as m

    client = QdrantClient(':memory:')
    collection = 'session5'
    try:
        for line in sys.stdin:
            request = json.loads(line)
            action = request['action']
            if action == 'reset':
                if client.collection_exists(collection):
                    client.delete_collection(collection)
                client.create_collection(
                    collection,
                    vectors_config={'dense': m.VectorParams(size=request['dimension'], distance=m.Distance.COSINE)},
                    sparse_vectors_config={'sparse': m.SparseVectorParams()} if request['hybrid'] else None,
                )
                result = None
            elif action == 'store':
                points = []
                for row in request['rows']:
                    vector = row['vector']
                    vectors = {'dense': vector['dense']}
                    if vector['sparse']:
                        weights = vector['sparse']
                        vectors['sparse'] = m.SparseVector(indices=list(map(int, weights)), values=list(weights.values()))
                    points.append(m.PointStruct(id=row['id'], vector=vectors, payload={
                        'workspace_id': 'benchmark', 'meeting_id': 'HT-01', 'segment_ids': row['segments'],
                    }))
                client.upsert(collection, points)
                result = client.count(collection, exact=True).count

            else:
                raise ValueError('Unknown index operation.')
            print(json.dumps({'result': result, 'peak': peak_memory()}), flush=True)
    finally:
        client.close()


if __name__ == '__main__':
    serve()
