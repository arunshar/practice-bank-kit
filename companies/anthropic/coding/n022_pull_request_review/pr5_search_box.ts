/** State of the chat search box. The view redraws from these fields. */
export class SearchBox {
  results: string[] = [];
  loading = false;
  failed = false;
  private search: (query: string) => Promise<string[]>;

  constructor(search: (query: string) => Promise<string[]>) {
    this.search = search;
  }

  /** Called on every key press with the full text of the box. */
  async type(query: string): Promise<void> {
    this.loading = true;
    this.results = await this.search(query);
    this.loading = false;
  }
}
