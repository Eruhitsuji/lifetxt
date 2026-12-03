const layoutUrl = {
  read(params, maxLength = 2048) {
    const values = params.getAll("layout");
    if (values.length !== 1 || values[0].length > maxLength) return null;
    try {
      const value = JSON.parse(values[0]);
      return value?.v === 1 ? value : null;
    } catch (_) {
      return null;
    }
  },
  write(layout, maxLength = Infinity, maxTargetLength = Infinity) {
    const url = new URL(location.href);
    const encoded = JSON.stringify({...layout, v: 1});
    if (encoded.length > maxLength) return false;
    url.searchParams.set("layout", encoded);
    if (url.pathname.length + url.search.length > maxTargetLength) return false;
    try { history.replaceState(history.state, "", url); }
    catch (_) { return false; }
    return true;
  },
};
