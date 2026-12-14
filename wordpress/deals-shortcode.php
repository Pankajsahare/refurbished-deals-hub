// v0.2.0 - WPCode PHP snippet (without opening PHP tag)
add_shortcode('sw_electronics_deals', function () {
    $data = get_transient('sw_deals_v2');
    if (false === $data) {
        $response = wp_remote_get('https://raw.githubusercontent.com/Pankajsahare/refurbished-deals-hub/main/data/deals.json', ['timeout'=>8,'limit_response_size'=>4000000]);
        if (!is_wp_error($response) && 200 === wp_remote_retrieve_response_code($response)) {
            $decoded = json_decode(wp_remote_retrieve_body($response), true);
            if (is_array($decoded) && isset($decoded['products']) && is_array($decoded['products'])) {
                $data = $decoded;
                set_transient('sw_deals_v1', $data, 15 * MINUTE_IN_SECONDS);
            }
        }
    }
    $id = wp_unique_id('sw-deals-');
    ob_start(); ?>
    <div class="sw-deals-root" id="<?php echo esc_attr($id); ?>">
      <section class="sw-sec sw-bg-navy"><div class="sw-in">
        <h1 style="color:white">Refurbished Electronics Deals</h1>
        <p style="color:white">Compare listed prices across four stores. Verify specifications, warranty and final price with the seller.</p>
      </div></section>
      <section class="sw-sec sw-bg-white"><div class="sw-in">
        <p>Last data refresh: <?php echo esc_html($data['updated'] ?? 'Not yet available'); ?></p>
        <label>Search <input type="search" class="sw-deals-search" placeholder="Model, brand or store"></label>
        <label>Maximum price (INR) <input type="number" class="sw-deals-budget" min="0" placeholder="Any budget"></label>
        <label>Store <select class="sw-deals-store"><option value="">All stores</option><?php foreach (['renewfyindia.com','newjaisa.com','saudewala.in','www.electronicsbazaar.com'] as $store): ?><option><?php echo esc_html($store); ?></option><?php endforeach; ?></select></label>
        <label>Sort <select class="sw-deals-sort"><option value="asc">Lowest price</option><option value="desc">Highest price</option></select></label>
        <label><input type="checkbox" class="sw-deals-only"> Saved offers only</label>
        <button type="button" class="sw-deals-export">Export CSV</button>
        <button type="button" class="sw-deals-compare">Compare selected (up to 4)</button>
        <div class="sw-deals-comparison" aria-live="polite"></div>
        <p class="sw-deals-count" aria-live="polite"></p>
        <?php if (empty($data['products'])): ?><p>No verified live offers available. Merchant feed approval or connection is pending.</p><?php endif; ?>
        <div class="sw-deals-grid">
        <?php foreach (($data['products'] ?? []) as $p):
            $host = wp_parse_url($p['url'] ?? '', PHP_URL_HOST);
            if (!in_array($host, ['renewfyindia.com','newjaisa.com','saudewala.in','www.electronicsbazaar.com'], true)) continue;
        ?>
          <article class="sw-deals-item" data-price="<?php echo esc_attr($p['price']); ?>" data-store="<?php echo esc_attr($p['store']); ?>" data-key="<?php echo esc_attr($p['id']); ?>" data-ram="<?php echo esc_attr($p['ram_gb'] ?? ''); ?>" data-ssd="<?php echo esc_attr($p['ssd_gb'] ?? ''); ?>">
            <h3><?php echo esc_html($p['name']); ?></h3>
            <p><?php echo esc_html($p['store']); ?></p>
            <strong>₹<?php echo esc_html(number_format_i18n((float)$p['price'],2)); ?></strong>
            <p>RAM: <?php echo esc_html(isset($p['ram_gb']) ? $p['ram_gb'].' GB' : 'Unknown'); ?> | SSD: <?php echo esc_html(isset($p['ssd_gb']) ? $p['ssd_gb'].' GB' : 'Unknown'); ?></p>
            <label><input type="checkbox" class="sw-deals-pick"> Compare</label> <button type="button" class="sw-deals-save">Save</button>
            <p><?php echo !empty($p['stale']) ? 'Stale price — verify with seller' : 'Listed price — verify with seller'; ?></p>
            <a class="sw-btn sw-btn--navy" data-sw-cta="electronics_visit_store" href="<?php echo esc_url($p['url']); ?>" target="_blank" rel="noopener noreferrer">Visit Store</a>
          </article>
        <?php endforeach; ?>
        </div>
        <h2>Source status</h2>
        <?php foreach (($data['sources'] ?? []) as $s): ?><p><?php echo esc_html($s['store'].' — '.$s['status']); ?></p><?php endforeach; ?>
      </div></section>
      <style>
      .sw-deals-root .sw-deals-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,260px),1fr));gap:16px}
      .sw-deals-root .sw-deals-item{padding:20px;border:1px solid #d9e1eb;border-radius:12px}
      .sw-deals-root .sw-deals-item[hidden]{display:none}
      .sw-deals-root input{max-width:100%;padding:10px;margin:8px}
      .sw-deals-root .sw-deals-item a,.sw-deals-root .sw-deals-item a:visited,.sw-deals-root .sw-deals-item a:hover,.sw-deals-root .sw-deals-item a:focus{background:#061428;color:#fff}
      </style>
      <script>
      (()=>{const root=document.getElementById(<?php echo wp_json_encode($id); ?>);if(!root)return;
      const search=root.querySelector('.sw-deals-search'),budget=root.querySelector('.sw-deals-budget'),items=[...root.querySelectorAll('.sw-deals-item')];
      const q=s=>root.querySelector(s),store=q('.sw-deals-store'),sort=q('.sw-deals-sort'),only=q('.sw-deals-only'),grid=q('.sw-deals-grid');
      let saved=new Set();try{saved=new Set(JSON.parse(localStorage.getItem('sw-deals-saved')||'[]'));}catch(e){}
      function filter(){let count=0;items.sort((a,b)=>(Number(a.dataset.price)-Number(b.dataset.price))*(sort.value==='asc'?1:-1)).forEach(el=>{grid.append(el);el.hidden=!(el.textContent.toLowerCase().includes(search.value.toLowerCase())&&(!budget.value||Number(el.dataset.price)<=Number(budget.value))&&(!store.value||el.dataset.store===store.value)&&(!only.checked||saved.has(el.dataset.key)));el.querySelector('.sw-deals-save').textContent=saved.has(el.dataset.key)?'Saved':'Save';if(!el.hidden)count++;});q('.sw-deals-count').textContent=count+' offers';}
      items.forEach(el=>el.querySelector('.sw-deals-save').addEventListener('click',()=>{const k=el.dataset.key;saved.has(k)?saved.delete(k):saved.add(k);try{localStorage.setItem('sw-deals-saved',JSON.stringify([...saved]));}catch(e){}filter();}));
      items.forEach(el=>el.querySelector('.sw-deals-pick').addEventListener('change',e=>{if(items.filter(x=>x.querySelector('.sw-deals-pick').checked).length>4)e.target.checked=false;}));
      q('.sw-deals-compare').addEventListener('click',()=>{const out=q('.sw-deals-comparison');out.replaceChildren();const selected=items.filter(el=>el.querySelector('.sw-deals-pick').checked);if(!selected.length){out.textContent='Select offers to compare.';return;}selected.forEach(el=>{const p=document.createElement('p');p.textContent=el.querySelector('h3').textContent+' | INR '+el.dataset.price+' | RAM: '+(el.dataset.ram||'Unknown')+' | SSD: '+(el.dataset.ssd||'Unknown');out.append(p);});});
      q('.sw-deals-export').addEventListener('click',()=>{const cell=v=>'"'+String(v).replace(/^[=+@-]/,"'      function filter(){let count=0;items.forEach(el=>{el.hidden=!(el.textContent.toLowerCase().includes(search.value.toLowerCase())&&(!budget.value||Number(el.dataset.price)<=Number(budget.value)));if(!el.hidden)count++;});root.querySelector('.sw-deals-count').textContent=count+' offers';}
      search.addEventListener('input',filter);budget.addEventListener('input',filter);filter();})();").replace(/"/g,'""')+'"';const rows=[['Product','Store','Price INR','RAM GB','SSD GB'],...items.filter(el=>!el.hidden).map(el=>[el.querySelector('h3').textContent,el.dataset.store,el.dataset.price,el.dataset.ram,el.dataset.ssd])];const url=URL.createObjectURL(new Blob([rows.map(row=>row.map(cell).join(',')).join('\n')],{type:'text/csv;charset=utf-8'}));const a=document.createElement('a');a.href=url;a.download='electronics-deals.csv';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);});
      [search,budget,store,sort,only].forEach(el=>el.addEventListener('input',filter));filter();})();
      </script>
    </div>
    <?php return ob_get_clean();
});
