// b078: reverse the order of the words in a string, and control the spacing.
// C++17. A word is a maximal run of bytes other than the ASCII space.
// UTF-8 text is safe, because no byte of a multi-byte character equals 0x20.
// Here n is the length and k is the number of words.

#include <algorithm>
#include <cstddef>
#include <string>
#include <string_view>
#include <vector>

namespace b078 {

// Words in reverse order with single spaces. O(n) time.
std::string reverse_words(std::string_view text) {
    std::string out;
    out.reserve(text.size());
    std::size_t end = text.size();
    while (true) {
        while (end > 0 && text[end - 1] == ' ') --end;
        if (end == 0) return out;
        std::size_t start = end;
        while (start > 0 && text[start - 1] != ' ') --start;
        if (!out.empty()) out += ' ';
        out.append(text.substr(start, end - start));
        end = start;
    }
}

// Gap i keeps its length and its place. O(n) time.
std::string reverse_words_keep_gaps(std::string_view text) {
    std::string out;
    out.reserve(text.size());
    std::size_t scan = 0;           // walks forward and supplies the gaps
    std::size_t end = text.size();  // walks backward and supplies the words
    while (scan < text.size()) {
        if (text[scan] == ' ') {
            out += ' ';
            ++scan;
            continue;
        }
        while (text[end - 1] == ' ') --end;
        std::size_t start = end;
        while (start > 0 && text[start - 1] != ' ') --start;
        out.append(text.substr(start, end - start));
        end = start;
        while (scan < text.size() && text[scan] != ' ') ++scan;
    }
    return out;
}

// Reverse everything, then repair each word. O(n) time, O(1) extra space.
void mirror_gaps_in_place(std::string& s) {
    std::reverse(s.begin(), s.end());
    auto first = s.begin();
    while (first != s.end()) {
        if (*first == ' ') {
            ++first;
            continue;
        }
        auto last = std::find(first, s.end(), ' ');
        std::reverse(first, last);
        first = last;
    }
}

namespace {

// Move the words left with one space between them. Return the new length.
std::size_t compact(std::string& s) {
    std::size_t write = 0;
    std::size_t read = 0;
    while (read < s.size()) {
        if (s[read] == ' ') {
            ++read;
            continue;
        }
        if (write > 0) s[write++] = ' ';
        while (read < s.size() && s[read] != ' ') s[write++] = s[read++];
    }
    return write;
}

void reverse_range(std::string& s, std::size_t first, std::size_t last) {
    std::reverse(s.begin() + static_cast<std::ptrdiff_t>(first),
                 s.begin() + static_cast<std::ptrdiff_t>(last));
}

}  // namespace

// The base rule in place. O(n) time, O(1) extra space.
void reverse_words_in_place(std::string& s) {
    mirror_gaps_in_place(s);
    s.resize(compact(s));
}

// Fixed gaps by swapping the outermost words. O(n * k) time, O(1) extra space.
void keep_gaps_in_place(std::string& s) {
    std::size_t left = 0;
    std::size_t right = s.size();  // the unfinished part is [left, right)
    while (true) {
        while (left < right && s[left] == ' ') ++left;
        while (left < right && s[right - 1] == ' ') --right;
        if (left == right) return;
        std::size_t left_end = left;
        while (left_end < right && s[left_end] != ' ') ++left_end;
        if (left_end == right) return;  // one word is left
        std::size_t right_start = right;
        while (s[right_start - 1] != ' ') --right_start;

        const std::size_t left_length = left_end - left;
        const std::size_t right_length = right - right_start;
        if (left_length == right_length) {
            std::swap_ranges(s.begin() + static_cast<std::ptrdiff_t>(left),
                             s.begin() + static_cast<std::ptrdiff_t>(left_end),
                             s.begin() + static_cast<std::ptrdiff_t>(right_start));
        } else {
            // A M B becomes B M A.
            reverse_range(s, left, right);
            reverse_range(s, left, left + right_length);
            reverse_range(s, left + right_length, right - left_length);
            reverse_range(s, right - left_length, right);
        }
        left += right_length;
        right -= left_length;
    }
}

// Fixed gaps with saved gap lengths. O(n) time, O(k) extra space.
void keep_gaps_in_place_linear(std::string& s) {
    std::vector<std::size_t> gaps{0};
    bool in_word = false;
    for (char ch : s) {
        if (ch != ' ') {
            in_word = true;
            continue;
        }
        if (in_word) {
            gaps.push_back(0);
            in_word = false;
        }
        ++gaps.back();
    }
    if (in_word) gaps.push_back(0);
    if (gaps.size() == 1) return;  // there is no word

    mirror_gaps_in_place(s);
    std::size_t read = compact(s);
    std::size_t write = s.size();
    for (std::size_t index = gaps.size() - 1; index > 0; --index) {
        for (std::size_t i = 0; i < gaps[index]; ++i) s[--write] = ' ';
        while (read > 0 && s[read - 1] != ' ') s[--write] = s[--read];
        if (read > 0) --read;  // skip the single separator
    }
    for (std::size_t i = 0; i < gaps[0]; ++i) s[i] = ' ';
}

}  // namespace b078
