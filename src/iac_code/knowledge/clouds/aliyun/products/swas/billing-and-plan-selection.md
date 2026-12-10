# 套餐计费与选型比较

相关入口：[轻量应用服务器产品指南](knowledge://clouds/aliyun/products/swas/swas.md)。

## 何时采用

比较套餐、预估包年包月费用或判断流量成本时使用本页。创建前先在[套餐与镜像查询](knowledge://clouds/aliyun/products/swas/availability.md)确定目标地域可用套餐，再结合本页计费口径做选择。

## 计费构成

- 套餐配置包含计算、存储和网络资源，按包年包月计费：套餐配置费用 × 购买时长。
- 数据盘可选，按包年包月计费：数据盘单价 × 容量 × 购买时长；数据盘购买与续费边界见[数据盘与套餐升配](knowledge://clouds/aliyun/products/swas/disk-and-upgrades.md)。
- 超额流量可选，按量付费：流量单价 × 超额流量。
- 创建快照和自定义镜像不收取费用，但数量与保留策略受产品限制，见[备份、快照与系统重置](knowledge://clouds/aliyun/products/swas/backup-and-reset.md)。

## 流量计费判断

- 套餐公网流量包为「无固定流量」时，流量费用已包含在套餐费用中，不产生额外流量费用。
- 套餐为固定每月流量配额时，配额用完后按实际超额流量按量计费。
- 判断以当前套餐说明与控制台流量监控为准，不凭峰值带宽推断流量无限；`Flow` 缺失时不推断为零或无限，解析规则见[套餐与镜像查询](knowledge://clouds/aliyun/products/swas/availability.md)。

## 价格比较口径

- `ListPlans.OriginPrice` 是套餐的包月参考价，不等于最终总价；年付折扣、活动优惠和额外数据盘会改变费用。
- 参考总价可按「包月价格 × 购买月数 × 台数」折算，但该值不包含年付折扣、活动优惠或额外数据盘等费用。
- 包月价、年付总价和活动价分别说明，比较时保持地域、套餐、购买时长、数量及费用范围一致。
- 首购、学生、新人或续费等活动价格受活动条件约束，不凭规格相同就认定用户可享受同一优惠；实际费用以当前购买或询价结果为准。

## 选型与升配的费用影响

- 容量不足时优先评估套餐升配；升配重启、保留项与不支持单独调整的边界见[数据盘与套餐升配](knowledge://clouds/aliyun/products/swas/disk-and-upgrades.md)。
- 需要更复杂资源配置时评估迁移到 ECS，入口判断见[轻量应用服务器产品指南](knowledge://clouds/aliyun/products/swas/swas.md)。

计费项定义见[计费项](https://help.aliyun.com/zh/simple-application-server/product-overview/billable-items)，套餐价格字段见 [ListPlans](https://help.aliyun.com/zh/simple-application-server/developer-reference/api-swas-open-2020-06-01-listplans)。
