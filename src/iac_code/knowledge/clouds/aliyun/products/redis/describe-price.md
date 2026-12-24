# Redis 新购询价与月价折算

- Redis 新购询价用 `DescribePrice`，`OrderType=BUY`。包年包月传 `ChargeType=PrePaid` 和月数 `Period`，省略计费方式默认按量。[接口文档](https://help.aliyun.com/zh/redis/developer-reference/api-r-kvstore-2015-01-01-describeprice-redis)
- Redis 双副本用 `NodeType=MASTER_SLAVE`。同规格的台数填 `Quantity`，`Instances` 用于传实例配置列表。
- Redis 包月报价取 `DescribePrice` 的订单原价 `Order.OriginalAmount` 或成交价 `Order.TradeAmount`，按 `Order.Currency`、数量和周期折算，不能把模块明细直接当作单台月价。
- 询价重试只修正报错字段，保留计费方式、周期、地域、规格和数量。若更改周期后订单金额不变，先核对计费方式并重询，未核实的费用单列，不计入合计。
