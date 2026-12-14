// v0.1.0 - WPCode PHP snippet (without opening PHP tag)
add_shortcode('sw_electronics_deals', function () {
    $data = get_transient('sw_deals_v1');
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
        <p class="sw-deals-count" aria-live="polite"></p>
        <?php if (empty($data['products'])): ?><p>No verified live offers available. Merchant feed approval or connection is pending.</p><?php endif; ?>
        <div class="sw-deals-grid">
        <?php foreach (($data['products'] ?? []) as $p):
            $host = wp_parse_url($p['url'] ?? '', PHP_URL_HOST);
            if (!in_array($host, ['renewfyindia.com','newjaisa.com','saudewala.in','www.electronicsbazaar.com'], true)) continue;
        ?>
          <article class="sw-deals-item" data-price="<?php echo esc_attr($p['price']); ?>">
            <h3><?php echo esc_html($p['name']); ?></h3>
            <p><?php echo esc_html($p['store']); ?></p>
            <strong>₹<?php echo esc_html(number_format_i18n((float)$p['price'],2)); ?></strong>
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
      function filter(){let count=0;items.forEach(el=>{el.hidden=!(el.textContent.toLowerCase().includes(search.value.toLowerCase())&&(!budget.value||Number(el.dataset.price)<=Number(budget.value)));if(!el.hidden)count++;});root.querySelector('.sw-deals-count').textContent=count+' offers';}
      search.addEventListener('input',filter);budget.addEventListener('input',filter);filter();})();
      </script>
    </div>
    <?php return ob_get_clean();
});
