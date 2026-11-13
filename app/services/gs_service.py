import numpy as np


def gram_schmidt(vectors: np.ndarray):
    """
    Принимает матрицу, где векторы — это столбцы.
    Возвращает ортонормированный базис (матрицу Q).
    """
    if vectors.size == 0:
        return np.array([])

    n, m = vectors.shape
    Q = np.zeros((n, m))

    for j in range(m):
        v = vectors[:, j].copy()

        # Вычитаем проекции на предыдущие векторы
        for i in range(j):
            u = Q[:, i]
            proj_coeff = np.dot(v, u) / np.dot(u, u)
            v = v - proj_coeff * u

        # Нормализуем
        norm = np.linalg.norm(v)
        if norm < 1e-10:
            continue

        Q[:, j] = v / norm

    return Q