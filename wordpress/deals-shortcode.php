<?php
/**
 * SW Electronics Deals Hub - WordPress Shortcode
 * Version: 0.3.0
 *
 * Shortcode: [sw_electronics_deals]
 *
 * Fetches deals.json from GitHub repository and renders
 * an interactive price comparison dashboard.
 *
 * Owner: Pankaj Sahare | advisor4u.in
 * Repository: https://github.com/Pankajsahare/refurbished-deals-hub
 */

// Prevent direct access
if (!defined('ABSPATH')) {
    exit;
}

/**
 * Main shortcode handler
 */
function sw_electronics_deals_shortcode($atts) {
    $atts = shortcode_atts([
        'repo' => 'Pankajsahare/refurbished-deals-hub',
        'branch' => 'main',
        'file' => 'data/deals.json',
        'title' => 'SW Electronics Deals Hub',
    ], $atts, 'sw_electronics_deals');

    // Build raw GitHub URL for deals.json
    $json_url = sprintf(
        'https://raw.githubusercontent.com/%s/%s/%s',
        sanitize_text_field($atts['repo']),
        sanitize_text_field($atts['branch']),
        sanitize_text_field($atts['file'])
    );

    // Fetch JSON with caching
    $deals_data = sw_fetch_deals_json($json_url);

    if (!$deals_data || empty($deals_data['deals'])) {
        return '<div class="sw-deals-error" style="padding:20px;background:#fef2f2;border:1px solid #fecaca;border-radius:8px;text-align:center;">
            <p style="color:#dc2626;margin:0;">⚠️ Unable to load deals data. Please try again later.</p>
            <p style="color:#6b7280;font-size:12px;margin-top:8px;">Data source: ' . esc_html($json_url) . '</p>
        </div>';
    }

    $deals = $deals_data['deals'];
    $metadata = isset($deals_data['metadata']) ? $deals_data['metadata'] : [];
    $total_deals = count($deals);
    $generated_at = isset($metadata['generatedAt']) ? $metadata['generatedAt'] : '';
    $sources = isset($metadata['sources']) ? $metadata['sources'] : [];

    // Get unique values for filters
    $brands = array_unique(array_column($deals, 'brand'));
    $processors = array_unique(array_column($deals, 'processor'));
    $source_list = array_unique(array_column($deals, 'source'));
    $categories = array_unique(array_column($deals, 'category'));
    sort($brands);
    sort($source_list);

    // Generate unique ID for this instance
    $instance_id = 'sw-deals-' . wp_generate_password(6, false);

    // Start output buffering
    ob_start();
    ?>
    <div id="<?php echo esc_attr($instance_id); ?>" class="sw-deals-hub" data-instance="<?php echo esc_attr($instance_id); ?>">
        <style>
            .sw-deals-hub {
                font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
                max-width: 1200px;
                margin: 0 auto;
                color: #1e293b;
            }
            .sw-deals-header {
                display: flex;
                align-items: center;
                justify-content: space-between;
                padding: 16px 0;
                border-bottom: 2px solid #e2e8f0;
                margin-bottom: 16px;
                flex-wrap: wrap;
                gap: 12px;
            }
            .sw-deals-header h2 {
                margin: 0;
                font-size: 1.4em;
                color: #1e40af;
            }
            .sw-deals-meta {
                display: flex;
                align-items: center;
                gap: 12px;
                font-size: 12px;
                color: #64748b;
                flex-wrap: wrap;
            }
            .sw-source-badge {
                display: inline-flex;
                align-items: center;
                gap: 4px;
                padding: 2px 8px;
                background: #f0fdf4;
                border: 1px solid #bbf7d0;
                border-radius: 12px;
                font-size: 11px;
                color: #166534;
            }
            .sw-source-badge .dot {
                width: 6px;
                height: 6px;
                border-radius: 50%;
                background: #22c55e;
            }
            .sw-search-bar {
                display: flex;
                gap: 8px;
                margin-bottom: 16px;
                flex-wrap: wrap;
            }
            .sw-search-input {
                flex: 1;
                min-width: 200px;
                padding: 10px 16px;
                border: 1px solid #e2e8f0;
                border-radius: 8px;
                font-size: 14px;
                outline: none;
                transition: border-color 0.2s;
            }
            .sw-search-input:focus {
                border-color: #3b82f6;
                box-shadow: 0 0 0 3px rgba(59,130,246,0.1);
            }
            .sw-filter-select {
                padding: 10px 12px;
                border: 1px solid #e2e8f0;
                border-radius: 8px;
                font-size: 13px;
                background: white;
                cursor: pointer;
                outline: none;
            }
            .sw-filter-select:focus {
                border-color: #3b82f6;
            }
            .sw-quick-filters {
                display: flex;
                gap: 6px;
                margin-bottom: 16px;
                flex-wrap: wrap;
            }
            .sw-quick-btn {
                padding: 6px 14px;
                border: 1px solid #e2e8f0;
                border-radius: 20px;
                font-size: 12px;
                background: #f8fafc;
                cursor: pointer;
                transition: all 0.2s;
                color: #475569;
            }
            .sw-quick-btn:hover {
                background: #e2e8f0;
            }
            .sw-quick-btn.active {
                background: #1d4ed8;
                color: white;
                border-color: #1d4ed8;
            }
            .sw-results-info {
                display: flex;
                justify-content: space-between;
                align-items: center;
                margin-bottom: 12px;
                font-size: 13px;
                color: #64748b;
            }
            .sw-deals-grid {
                display: grid;
                grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
                gap: 16px;
                margin-bottom: 24px;
            }
            .sw-deal-card {
                background: white;
                border: 1px solid #e2e8f0;
                border-radius: 12px;
                overflow: hidden;
                transition: box-shadow 0.2s, transform 0.2s;
            }
            .sw-deal-card:hover {
                box-shadow: 0 4px 12px rgba(0,0,0,0.08);
                transform: translateY(-2px);
            }
            .sw-deal-image {
                height: 160px;
                background: #f8fafc;
                display: flex;
                align-items: center;
                justify-content: center;
                position: relative;
                overflow: hidden;
            }
            .sw-deal-image img {
                max-width: 90%;
                max-height: 90%;
                object-fit: contain;
            }
            .sw-deal-badges {
                position: absolute;
                top: 8px;
                left: 8px;
                display: flex;
                flex-direction: column;
                gap: 4px;
            }
            .sw-badge {
                padding: 2px 8px;
                border-radius: 4px;
                font-size: 11px;
                font-weight: 600;
            }
            .sw-badge-score {
                background: #1d4ed8;
                color: white;
            }
            .sw-badge-discount {
                background: #dc2626;
                color: white;
            }
            .sw-badge-source {
                position: absolute;
                bottom: 8px;
                left: 8px;
                background: rgba(255,255,255,0.9);
                padding: 2px 8px;
                border-radius: 4px;
                font-size: 11px;
                color: #475569;
            }
            .sw-deal-content {
                padding: 12px;
            }
            .sw-deal-name {
                font-size: 13px;
                font-weight: 500;
                color: #1e293b;
                margin: 0 0 8px 0;
                line-height: 1.4;
                display: -webkit-box;
                -webkit-line-clamp: 2;
                -webkit-box-orient: vertical;
                overflow: hidden;
            }
            .sw-deal-specs {
                display: flex;
                flex-wrap: wrap;
                gap: 4px;
                margin-bottom: 8px;
            }
            .sw-spec-tag {
                font-size: 11px;
                padding: 2px 6px;
                border-radius: 4px;
                background: #f1f5f9;
                color: #475569;
            }
            .sw-spec-tag.ram { background: #eff6ff; color: #1d4ed8; }
            .sw-spec-tag.storage { background: #faf5ff; color: #7c3aed; }
            .sw-deal-info {
                display: flex;
                justify-content: space-between;
                align-items: center;
                font-size: 11px;
                color: #64748b;
                margin-bottom: 8px;
            }
            .sw-deal-price {
                font-size: 20px;
                font-weight: 700;
                color: #1d4ed8;
            }
            .sw-deal-old-price {
                font-size: 13px;
                color: #94a3b8;
                text-decoration: line-through;
                margin-left: 8px;
            }
            .sw-deal-link {
                display: block;
                text-align: center;
                padding: 8px 16px;
                background: linear-gradient(135deg, #1d4ed8, #4338ca);
                color: white;
                text-decoration: none;
                border-radius: 8px;
                font-size: 13px;
                font-weight: 500;
                margin-top: 8px;
                transition: opacity 0.2s;
            }
            .sw-deal-link:hover {
                opacity: 0.9;
                color: white;
                text-decoration: none;
            }
            .sw-empty-state {
                text-align: center;
                padding: 40px 20px;
                color: #64748b;
            }
            .sw-footer {
                border-top: 1px solid #e2e8f0;
                padding-top: 16px;
                font-size: 11px;
                color: #94a3b8;
                text-align: center;
            }
            @media (max-width: 640px) {
                .sw-deals-grid {
                    grid-template-columns: 1fr;
                }
                .sw-deals-header {
                    flex-direction: column;
                    align-items: flex-start;
                }
                .sw-search-bar {
                    flex-direction: column;
                }
            }
        </style>

        <!-- Header -->
        <div class="sw-deals-header">
            <h2>🛒 <?php echo esc_html($atts['title']); ?></h2>
            <div class="sw-deals-meta">
                <span>📊 <?php echo esc_html($total_deals); ?> deals</span>
                <?php foreach ($source_list as $source): ?>
                    <span class="sw-source-badge">
                        <span class="dot"></span>
                        <?php echo esc_html($source); ?>
                    </span>
                <?php endforeach; ?>
                <?php if ($generated_at): ?>
                    <span>🕐 Updated: <span id="<?php echo esc_attr($instance_id); ?>-time"></span></span>
                <?php endif; ?>
            </div>
        </div>

        <!-- Search & Filters -->
        <div class="sw-search-bar">
            <input type="text" class="sw-search-input" id="<?php echo esc_attr($instance_id); ?>-search" placeholder="🔍 Search laptops, brands, processors..." />
            <select class="sw-filter-select" id="<?php echo esc_attr($instance_id); ?>-source">
                <option value="all">All Stores</option>
                <?php foreach ($source_list as $source): ?>
                    <option value="<?php echo esc_attr($source); ?>"><?php echo esc_html($source); ?></option>
                <?php endforeach; ?>
            </select>
            <select class="sw-filter-select" id="<?php echo esc_attr($instance_id); ?>-sort">
                <option value="score">Best Deals</option>
                <option value="price-asc">Price: Low → High</option>
                <option value="price-desc">Price: High → Low</option>
                <option value="ram">RAM: High → Low</option>
                <option value="discount">Discount: High → Low</option>
            </select>
        </div>

        <!-- Quick Filters -->
        <div class="sw-quick-filters">
            <button class="sw-quick-btn active" data-filter="all">🖥️ All</button>
            <button class="sw-quick-btn" data-filter="student">🎓 Student (Under ₹30K)</button>
            <button class="sw-quick-btn" data-filter="office">💼 Office (8GB+ RAM)</button>
            <button class="sw-quick-btn" data-filter="coding">💻 Coding (i5+/16GB+)</button>
            <button class="sw-quick-btn" data-filter="budget">💰 Budget (Under ₹20K)</button>
        </div>

        <!-- Results Info -->
        <div class="sw-results-info">
            <span id="<?php echo esc_attr($instance_id); ?>-count">Showing <?php echo esc_html($total_deals); ?> deals</span>
            <button class="sw-quick-btn" id="<?php echo esc_attr($instance_id); ?>-export">📥 Export CSV</button>
        </div>

        <!-- Deals Grid -->
        <div class="sw-deals-grid" id="<?php echo esc_attr($instance_id); ?>-grid">
            <?php foreach ($deals as $deal): ?>
                <div class="sw-deal-card"
                     data-name="<?php echo esc_attr(strtolower($deal['name'])); ?>"
                     data-brand="<?php echo esc_attr(strtolower($deal['brand'])); ?>"
                     data-source="<?php echo esc_attr($deal['source']); ?>"
                     data-price="<?php echo esc_attr($deal['price']); ?>"
                     data-ram="<?php echo esc_attr($deal['ram']); ?>"
                     data-storage="<?php echo esc_attr($deal['storage']); ?>"
                     data-processor="<?php echo esc_attr(strtolower($deal['processor'])); ?>"
                     data-gen="<?php echo esc_attr(strtolower($deal['processorGen'])); ?>"
                     data-score="<?php echo esc_attr($deal['dealScore']); ?>"
                     data-discount="<?php echo esc_attr($deal['discountPercent']); ?>"
                     data-category="<?php echo esc_attr(strtolower($deal['category'])); ?>"
                     data-url="<?php echo esc_url($deal['url']); ?>">

                    <div class="sw-deal-image">
                        <?php if (!empty($deal['image'])): ?>
                            <img src="<?php echo esc_url($deal['image']); ?>" alt="<?php echo esc_attr($deal['name']); ?>" loading="lazy" />
                        <?php else: ?>
                            <span style="font-size:40px;">💻</span>
                        <?php endif; ?>
                        <div class="sw-deal-badges">
                            <span class="sw-badge sw-badge-score">⭐ <?php echo esc_html($deal['dealScore']); ?></span>
                            <?php if ($deal['discountPercent'] > 0): ?>
                                <span class="sw-badge sw-badge-discount"><?php echo esc_html($deal['discountPercent']); ?>% OFF</span>
                            <?php endif; ?>
                        </div>
                        <span class="sw-badge-source"><?php echo esc_html($deal['source']); ?></span>
                    </div>

                    <div class="sw-deal-content">
                        <h3 class="sw-deal-name"><?php echo esc_html($deal['name']); ?></h3>

                        <div class="sw-deal-specs">
                            <span class="sw-spec-tag"><?php echo esc_html($deal['processor']); ?> <?php echo esc_html($deal['processorGen']); ?></span>
                            <span class="sw-spec-tag ram"><?php echo esc_html($deal['ram']); ?>GB RAM</span>
                            <span class="sw-spec-tag storage"><?php echo esc_html($deal['storage']); ?>GB <?php echo esc_html($deal['storageType']); ?></span>
                        </div>

                        <div class="sw-deal-info">
                            <span><?php echo esc_html($deal['condition']); ?> • 🛡️ <?php echo esc_html($deal['warranty']); ?></span>
                            <span><?php echo esc_html($deal['inStock'] ? '✅ In Stock' : '❌ Out of Stock'); ?></span>
                        </div>

                        <div>
                            <span class="sw-deal-price">₹<?php echo number_format($deal['price']); ?></span>
                            <?php if (!empty($deal['originalPrice']) && $deal['originalPrice'] > $deal['price']): ?>
                                <span class="sw-deal-old-price">₹<?php echo number_format($deal['originalPrice']); ?></span>
                            <?php endif; ?>
                        </div>

                        <a href="<?php echo esc_url($deal['url']); ?>" target="_blank" rel="noopener noreferrer" class="sw-deal-link">
                            Visit <?php echo esc_html($deal['source']); ?> →
                        </a>
                    </div>
                </div>
            <?php endforeach; ?>
        </div>

        <!-- Empty State -->
        <div class="sw-empty-state" id="<?php echo esc_attr($instance_id); ?>-empty" style="display:none;">
            <p style="font-size:32px;">🔍</p>
            <p>No deals found matching your criteria.</p>
        </div>

        <!-- Footer -->
        <div class="sw-footer">
            <p>SW Electronics Deals Hub • Data from <?php echo esc_html(implode(', ', $source_list)); ?> • Auto-refreshed every 6 hours</p>
            <p>For personal use only • <a href="https://www.advisor4u.in/best-electronics-deals/" style="color:#64748b;">advisor4u.in</a></p>
        </div>

        <script>
        (function() {
            var instanceId = '<?php echo esc_js($instance_id); ?>';
            var grid = document.getElementById(instanceId + '-grid');
            var cards = grid.querySelectorAll('.sw-deal-card');
            var searchInput = document.getElementById(instanceId + '-search');
            var sourceSelect = document.getElementById(instanceId + '-source');
            var sortSelect = document.getElementById(instanceId + '-sort');
            var countEl = document.getElementById(instanceId + '-count');
            var emptyEl = document.getElementById(instanceId + '-empty');
            var quickBtns = document.querySelectorAll('#' + instanceId + ' .sw-quick-btn[data-filter]');
            var exportBtn = document.getElementById(instanceId + '-export');
            var currentFilter = 'all';

            // Update time
            var timeEl = document.getElementById(instanceId + '-time');
            if (timeEl && '<?php echo esc_js($generated_at); ?>') {
                var d = new Date('<?php echo esc_js($generated_at); ?>');
                var now = new Date();
                var diffH = Math.floor((now - d) / 3600000);
                timeEl.textContent = diffH < 1 ? 'Just now' : diffH + 'h ago';
            }

            function filterAndSort() {
                var query = searchInput.value.toLowerCase();
                var source = sourceSelect.value;
                var sort = sortSelect.value;
                var visible = 0;

                cards.forEach(function(card) {
                    var name = card.dataset.name;
                    var brand = card.dataset.brand;
                    var cardSource = card.dataset.source;
                    var price = parseInt(card.dataset.price);
                    var ram = parseInt(card.dataset.ram);
                    var processor = card.dataset.processor;
                    var gen = card.dataset.gen;
                    var category = card.dataset.category;

                    var show = true;

                    // Search
                    if (query && name.indexOf(query) === -1 && brand.indexOf(query) === -1 && processor.indexOf(query) === -1) {
                        show = false;
                    }

                    // Source
                    if (source !== 'all' && cardSource !== source) {
                        show = false;
                    }

                    // Quick filter
                    if (currentFilter === 'student' && price > 30000) show = false;
                    if (currentFilter === 'office' && ram < 8) show = false;
                    if (currentFilter === 'coding' && ram < 16 && processor.indexOf('i5') === -1 && processor.indexOf('i7') === -1 && processor.indexOf('ryzen') === -1) show = false;
                    if (currentFilter === 'budget' && price > 20000) show = false;

                    card.style.display = show ? '' : 'none';
                    if (show) visible++;
                });

                // Sort visible cards
                var visibleCards = Array.from(cards).filter(function(c) { return c.style.display !== 'none'; });
                visibleCards.sort(function(a, b) {
                    switch(sort) {
                        case 'price-asc': return parseInt(a.dataset.price) - parseInt(b.dataset.price);
                        case 'price-desc': return parseInt(b.dataset.price) - parseInt(a.dataset.price);
                        case 'ram': return parseInt(b.dataset.ram) - parseInt(a.dataset.ram);
                        case 'discount': return parseInt(b.dataset.discount) - parseInt(a.dataset.discount);
                        default: return parseInt(b.dataset.score) - parseInt(a.dataset.score);
                    }
                });
                visibleCards.forEach(function(card) { grid.appendChild(card); });

                countEl.textContent = 'Showing ' + visible + ' deals';
                emptyEl.style.display = visible === 0 ? '' : 'none';
                grid.style.display = visible === 0 ? 'none' : '';
            }

            // Event listeners
            searchInput.addEventListener('input', filterAndSort);
            sourceSelect.addEventListener('change', filterAndSort);
            sortSelect.addEventListener('change', filterAndSort);

            quickBtns.forEach(function(btn) {
                btn.addEventListener('click', function() {
                    quickBtns.forEach(function(b) { b.classList.remove('active'); });
                    btn.classList.add('active');
                    currentFilter = btn.dataset.filter;
                    filterAndSort();
                });
            });

            // CSV Export
            exportBtn.addEventListener('click', function() {
                var rows = [['Name','Brand','Processor','RAM','Storage','Price','Source','Score','URL']];
                cards.forEach(function(card) {
                    if (card.style.display !== 'none') {
                        rows.push([
                            card.querySelector('.sw-deal-name').textContent.replace(/"/g,''),
                            card.dataset.brand,
                            card.dataset.processor + ' ' + card.dataset.gen,
                            card.dataset.ram + 'GB',
                            card.dataset.storage + 'GB',
                            card.dataset.price,
                            card.dataset.source,
                            card.dataset.score,
                            card.dataset.url
                        ]);
                    }
                });
                var csv = rows.map(function(r) { return r.map(function(c) { return '"' + String(c).replace(/"/g,'""') + '"'; }).join(','); }).join('\n');
                var blob = new Blob([csv], {type:'text/csv;charset=utf-8;'});
                var a = document.createElement('a');
                a.href = URL.createObjectURL(blob);
                a.download = 'refurbished-deals-' + new Date().toISOString().split('T')[0] + '.csv';
                a.click();
            });
        })();
        </script>
    </div>
    <?php
    return ob_get_clean();
}

/**
 * Fetch and cache deals JSON
 */
function sw_fetch_deals_json($url) {
    $cache_key = 'sw_deals_json_' . md5($url);
    $cache_time = 6 * HOUR_IN_SECONDS; // 6 hours

    // Check transient cache
    $cached = get_transient($cache_key);
    if ($cached !== false) {
        return $cached;
    }

    // Fetch from GitHub
    $response = wp_remote_get($url, [
        'timeout' => 30,
        'headers' => [
            'Accept' => 'application/json',
            'User-Agent' => 'SWDealsHub-WP/1.0 (advisor4u.in)',
        ],
    ]);

    if (is_wp_error($response)) {
        error_log('SW Deals Hub: Fetch error - ' . $response->get_error_message());
        return null;
    }

    $body = wp_remote_retrieve_body($response);
    $data = json_decode($body, true);

    if (json_last_error() !== JSON_ERROR_NONE) {
        error_log('SW Deals Hub: JSON parse error - ' . json_last_error_msg());
        return null;
    }

    // Cache the result
    set_transient($cache_key, $data, $cache_time);

    return $data;
}

// Register shortcode
add_shortcode('sw_electronics_deals', 'sw_electronics_deals_shortcode');
