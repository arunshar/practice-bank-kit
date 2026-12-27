// a013 in C++17: decide whether one word can be traced through a letter grid.
#pragma once

#include <stdexcept>
#include <string>
#include <vector>

using Board = std::vector<std::string>;

namespace detail {

// Returns true when word[index..] can be spelled by a path that starts at
// (row, col) and avoids every cell that is already marked in used.
inline bool trace(const Board& board, const std::string& word, int row, int col,
                  std::size_t index, std::vector<std::vector<char>>& used) {
    const int rows = static_cast<int>(board.size());
    const int cols = static_cast<int>(board[0].size());
    if (row < 0 || row >= rows || col < 0 || col >= cols) return false;
    if (used[row][col] || board[row][col] != word[index]) return false;
    if (index + 1 == word.size()) return true;

    used[row][col] = 1;
    const bool ok = trace(board, word, row - 1, col, index + 1, used) ||
                    trace(board, word, row, col - 1, index + 1, used) ||
                    trace(board, word, row, col + 1, index + 1, used) ||
                    trace(board, word, row + 1, col, index + 1, used);
    used[row][col] = 0;  // Undo the mark on success and on failure.
    return ok;
}

}  // namespace detail

// Returns true when a path of side-adjacent, distinct cells spells the word.
// Throws std::invalid_argument for an empty or ragged board or an empty word.
inline bool word_exists(const Board& board, const std::string& word) {
    if (board.empty() || board[0].empty() || word.empty())
        throw std::invalid_argument("board and word must be nonempty");
    for (const std::string& row : board)
        if (row.size() != board[0].size())
            throw std::invalid_argument("board rows must have equal length");

    const std::size_t rows = board.size(), cols = board[0].size();
    // This check also bounds the recursion depth by the number of cells.
    if (word.size() > rows * cols) return false;

    std::vector<std::vector<char>> used(rows, std::vector<char>(cols, 0));
    for (std::size_t row = 0; row < rows; ++row)
        for (std::size_t col = 0; col < cols; ++col)
            if (detail::trace(board, word, static_cast<int>(row),
                              static_cast<int>(col), 0, used))
                return true;
    return false;
}
