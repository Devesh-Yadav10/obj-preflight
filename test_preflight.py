import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from preflight import inspect

tile = Path(__file__).with_name('tile.obj').read_text().splitlines()


class MeshTests(unittest.TestCase):
    def test_quad(self):
        self.assertEqual(inspect(tile, 2), (4, 2, []))

    def test_relative(self):
        self.assertEqual(inspect(tile[:-1]+['f -3/1 -2/2 -1/3 # ok']), (4, 1, []))

    def test_budget(self):
        self.assertIn('exceeded', inspect(tile, 1)[2][0])

    def test_duplicate(self):
        self.assertIn('line 5', inspect(tile+['f 4 3 2 1'])[2][0])

    def test_bad_faces(self):
        for face in ['1 2 0', '1 1 2', '1 2 5', '-5 2 3', '1 2', 'a b c']:
            with self.subTest(face=face):
                self.assertTrue(inspect(tile+['f '+face])[2])

    def test_obj_numeric_tokens(self):
        points = ['v 0 0 0', 'v +1.e0 0 0', 'v 0 .5 0']
        self.assertEqual(inspect(points + ['f +1 -2 -1']), (3, 1, []))
        for token in ('1_0', '\uff11'):
            with self.subTest(coordinate=token):
                _, triangles, issues = inspect([f'v {token} 0 0'] + points[1:] + ['f 1 2 3'])
                self.assertEqual(triangles, 0)
                self.assertIn('line 1:', issues[0])
        for token in ('0_1', '\uff11'):
            with self.subTest(index=token):
                _, triangles, issues = inspect(points + [f'f {token} 2 3'])
                self.assertEqual(triangles, 0)
                self.assertIn('line 4:', issues[0])

    def test_flat(self):
        self.assertIn('zero-area', inspect(tile+['v 2 0 0', 'f 1 2 5'])[2][0])

    def test_invalid_point(self):
        self.assertEqual(len(inspect(tile+['v nan 0 0', 'f 1 2 5'])[2]), 2)

    def test_empty(self):
        self.assertTrue(inspect([])[2])


class UnusedVertexTests(unittest.TestCase):
    def run_cli(self, *args):
        script = Path(__file__).with_name('preflight.py')
        return subprocess.run(
            [sys.executable, str(script), *args], capture_output=True, text=True
        )

    def test_reports_per_file_only_when_requested(self):
        sample = Path(__file__).with_name('tile.obj')
        with tempfile.TemporaryDirectory() as directory:
            loose = Path(directory) / 'loose.obj'
            loose.write_text('\n'.join(tile + ['v 2 2 2', '']), encoding='utf-8')
            result = self.run_cli('--unused', str(sample), str(loose))
            default = self.run_cli(str(loose))

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(), [
            f'{sample}: 4 vertex records, 2 estimated triangles',
            '  0 unused vertices',
            f'{loose}: 5 vertex records, 2 estimated triangles',
            '  1 unused vertex',
        ])
        self.assertEqual(default.returncode, 0, default.stderr)
        self.assertEqual(default.stdout, f'{loose}: 5 vertex records, 2 estimated triangles\n')

    def test_ignores_invalid_vertices_and_faces_with_relative_indices(self):
        lines = tile[:-1] + ['v nan 0 0', 'f -5/1 -4/2 -3/3', 'f 1 4 5', 'f 1 4 4']
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'mesh.obj'
            path.write_text('\n'.join(lines) + '\n', encoding='utf-8')
            result = self.run_cli('--unused', str(path))

        self.assertEqual(result.returncode, 1)
        self.assertIn('  1 unused vertex\n', result.stdout)
        self.assertIn('invalid vertex reference 5', result.stdout)
        self.assertIn('repeated vertex index', result.stdout)
