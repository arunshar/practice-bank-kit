# d052: Solution

**Clarifying questions:**

1. What fields does a product have, and is price a number of cents?
2. Does `quantity` mean stock on hand, and may the cart go above it?
3. What should happen when I add an id that already exists, or delete one that does not?
4. What happens to the cart when a product is deleted, repriced or has its stock lowered?
5. Is the item count the number of units or the number of different products?
6. Do I need checkout, removal from the cart, a server or persistence?
7. How large is the catalog, and are all rows the same height?

**Brute force:** Keep the products in an array and the cart as a list with one entry per unit. Each operation finds the product by scanning, which costs $O(n)$. The count and total are recomputed by scanning the units and looking each one up, which costs $O(u \cdot n)$ for $u$ units and $n$ products.

**Optimal approach:** Store products in a map from id to product, and the cart in a map from id to units. A map that keeps insertion order also gives the display order. The key insight is that the page has one source of truth for each fact. The cart stores only ids and units, so names and prices are read from the product map. A price change therefore reaches the cart without extra work. Stock and delete changes do need one rule: the cart is trimmed in the same state change as the product.

The Python model also keeps a running count and total, and one function adjusts both. In React, I would derive the two numbers with `useMemo` from the two maps. That is simpler and it cannot drift, and it costs one pass over the cart lines.

**Why it is optimal:** Each operation in the Python model touches one product and one cart line, so it takes expected constant time. An operation has to read its id, so it cannot do less than constant work. `snapshot` returns all $n$ products, so it needs at least $n$ steps to write them out.

**Complexity:** Let $n$ be the number of products and $k$ the number of cart lines.

| Operation | Python model | React reducer below |
|---|---|---|
| add, update, delete product | $O(1)$ expected | $O(n)$, plus $O(k)$ when the cart changes |
| add to cart | $O(1)$ expected | $O(k)$ |
| count and total | $O(1)$ | $O(k)$ |
| snapshot or full list | $O(n)$ | $O(n)$ |

Space is $O(n + k)$. The reducer copies the map that changes, so that React sees a new reference. Rendering thousands of DOM rows is likely to cost much more than that copy, and a profiler run would confirm it.

**Variants:** No variants were reported. A likely extension (my guess) is a remove button in the cart. It lowers the units by one and deletes the line at 0.

**Follow-ups:**

**How does the page perform with thousands of products?** I would first measure with the React Profiler at 5,000 products. I expect these costs and fixes, in this order.

1. **Too many DOM nodes:** Draw only the rows near the visible part of the list, plus a few extra rows. This is called windowing or virtualization, and `react-window` is one library for it. The number of rows in the DOM then depends on the screen height. The code below does this by hand with a fixed row height.
2. **Rows that redraw without a change:** Wrap the row in `React.memo`, pass it simple values, and give it a callback that stays the same. `dispatch` from `useReducer` is already stable.
3. **Keys:** Use the product id as the key. An index key makes React reuse the wrong row state after a delete.
4. **Search and filter:** Keep the typed text urgent and filter with `useDeferredValue`, or debounce a server request.
5. **Data loading:** A real store would page the catalog from the server and keep the cart there. The server must check stock again, because the browser's copy can be stale.

The costs of windowing are real. The browser's find-in-page misses rows that are not drawn, screen readers need the list size to be declared, and rows of varying height need measuring.

**Pitfalls:**

- A plain JavaScript object used as a map lists integer-like keys such as `"10"` first, in numeric order. Use `Map`.
- Changing a map in place keeps the same reference, so React may not redraw.
- Copying name and price into the cart leaves stale prices after an update.
- Forgetting to trim the cart when stock drops breaks the stock rule.
- Two quick clicks can both pass a stock check made in the component. Check inside the reducer, which sees the latest state.
- Money as floating-point dollars gives rounding errors. Keep integer cents.
- `Number("")` is 0 in JavaScript, so an empty price field would silently become free.
- In Python, `isinstance(True, int)` is true, so check `type(value) is int`.

**How to say it in the interview:**

1. "I will confirm the rules first: unique ids, cents, stock limits, and what deleting does to the cart."
2. "My state is a product map and a cart map of id to units. Count and total are derived."
3. "All changes go through one reducer, so every rule lives in one place and I can test it without the page."
4. "Next I build the form, the product rows and the cart summary, and I run the acceptance case: two apples make 500 cents and the third add is refused."
5. "For thousands of products I would profile, then draw only visible rows and memoize them."
6. "With a server, I would page the catalog and have the server check stock."

## React code

**Run status:** The first block (plain JavaScript) was run with Node. It agreed with the Python model on 25,000 random actions. The JSX block was **not run**, and no browser was used.

The reducer and the row range:

```js
export const initialState = { products: new Map(), cart: new Map(), error: null };

const isText = (v) => typeof v === "string" && v.trim() !== "";
const isCount = (v) => Number.isSafeInteger(v) && v >= 0;
const isValid = (p) =>
  Object.keys(p).length === 4 &&
  isText(p.id) && isText(p.name) && isCount(p.price) && isCount(p.quantity);

const reject = (state, error) => ({ ...state, error });

export function reducer(state, action) {
  const id = action.type === "addProduct" ? action.product.id : action.id;
  const old = state.products.get(id);
  // A map is copied only when it changes, so an unchanged one keeps its reference.
  let { products, cart } = state;
  const units = cart.get(id) ?? 0;
  const setUnits = (next) => {
    cart = new Map(cart);
    if (next > 0) cart.set(id, next);
    else cart.delete(id);
  };

  switch (action.type) {
    case "addProduct":
      if (old) return reject(state, `Product ${id} already exists.`);
      if (!isValid(action.product)) return reject(state, "Check the fields.");
      products = new Map(products).set(id, { ...action.product });
      break;
    case "updateProduct": {
      if (!old) return reject(state, `Unknown product ${id}.`);
      const next = { ...old, ...action.changes };
      if ("id" in action.changes || !isValid(next)) return reject(state, "Check the fields.");
      products = new Map(products).set(id, next);
      if (units > next.quantity) setUnits(next.quantity);
      break;
    }
    case "deleteProduct":
      if (old) {
        products = new Map(products);
        products.delete(id);
      }
      if (units > 0) setUnits(0);
      break;
    case "addToCart":
      if (!old) return reject(state, `Unknown product ${id}.`);
      if (units >= old.quantity) return reject(state, `No more stock of ${old.name}.`);
      setUnits(units + 1);
      break;
    default:
      throw new Error(`Unknown action ${action.type}`);
  }
  return { products, cart, error: null };
}

export function cartSummary(products, cart) {
  let count = 0;
  let total = 0;
  for (const [id, units] of cart) {
    count += units;
    total += units * products.get(id).price;
  }
  return { count, total };
}

// Indexes [first, end) of the rows to draw.
export function visibleRange(scrollTop, height, rowHeight, total, extra = 5) {
  const first = Math.max(0, Math.min(total, Math.floor(scrollTop / rowHeight)) - extra);
  const end = Math.min(total, Math.ceil((scrollTop + height) / rowHeight) + extra);
  return [first, Math.max(first, end)];
}
```

The components:

```jsx
import React, { memo, useMemo, useReducer, useState } from "react";
import { initialState, reducer, cartSummary, visibleRange } from "./store";

const ROW = 40;
const HEIGHT = 400;
const money = (cents) => `$${(cents / 100).toFixed(2)}`;
const toCount = (text) => (/^[0-9]+$/.test(text) ? Number(text) : NaN);
const EMPTY = { id: "", name: "", price: "", quantity: "" };

function ProductForm({ dispatch }) {
  const [form, setForm] = useState(EMPTY);
  const submit = (event) => {
    event.preventDefault();
    const fields = {
      name: form.name,
      price: toCount(form.price),
      quantity: toCount(form.quantity),
    };
    // The clicked button says whether this is an add or an update.
    if (event.nativeEvent.submitter.value === "update") {
      dispatch({ type: "updateProduct", id: form.id, changes: fields });
    } else {
      dispatch({ type: "addProduct", product: { id: form.id, ...fields } });
    }
  };
  return (
    <form onSubmit={submit}>
      {Object.keys(EMPTY).map((key) => (
        <label key={key}>
          {key === "price" ? "price (cents)" : key}
          <input
            value={form[key]}
            onChange={(e) => setForm({ ...form, [key]: e.target.value })}
          />
        </label>
      ))}
      <button value="add">Add</button>
      <button value="update">Update</button>
    </form>
  );
}

const ProductRow = memo(function ProductRow({ product, inCart, dispatch }) {
  const { id, name, price, quantity } = product;
  return (
    <div role="listitem" style={{ height: ROW }}>
      {name} ({id}) {money(price)}, stock {quantity}, in cart {inCart}
      <button
        disabled={inCart >= quantity}
        onClick={() => dispatch({ type: "addToCart", id })}
      >
        Add to cart
      </button>
      <button onClick={() => dispatch({ type: "deleteProduct", id })}>
        Delete
      </button>
    </div>
  );
});

function ProductList({ products, cart, dispatch }) {
  const [scrollTop, setScrollTop] = useState(0);
  const list = useMemo(() => Array.from(products.values()), [products]);
  const [first, end] = visibleRange(scrollTop, HEIGHT, ROW, list.length);
  return (
    <div
      style={{ height: HEIGHT, overflowY: "auto" }}
      onScroll={(e) => setScrollTop(e.currentTarget.scrollTop)}
    >
      <div role="list" style={{ height: list.length * ROW, position: "relative" }}>
        <div style={{ position: "absolute", top: first * ROW, width: "100%" }}>
          {list.slice(first, end).map((product) => (
            <ProductRow
              key={product.id}
              product={product}
              inCart={cart.get(product.id) ?? 0}
              dispatch={dispatch}
            />
          ))}
        </div>
      </div>
    </div>
  );
}

export default function App() {
  const [state, dispatch] = useReducer(reducer, initialState);
  const { count, total } = useMemo(
    () => cartSummary(state.products, state.cart),
    [state.products, state.cart]
  );
  return (
    <main>
      <ProductForm dispatch={dispatch} />
      {state.error && <p role="alert">{state.error}</p>}
      <p>Cart: {count} items, {money(total)}</p>
      <ProductList products={state.products} cart={state.cart} dispatch={dispatch} />
    </main>
  );
}
```

The button is disabled when the stock is used up, so the page does not show the rejection message for that case. The reducer still refuses the action. If the interviewer wants a visible message, remove the `disabled` line.
