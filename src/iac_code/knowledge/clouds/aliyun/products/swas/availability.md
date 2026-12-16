# 套餐与镜像查询

相关选型：[产品指南](knowledge://clouds/aliyun/products/swas/swas.md)。

## 镜像与套餐选择

- 标准应用或容器环境优先选择应用镜像（如 WordPress、Docker）；自定义技术栈选择兼容的系统镜像；复制已配置环境使用自定义镜像。核对镜像描述中的系统与组件版本，不按返回顺序取第一项。
- 套餐与镜像按地域独立提供，先查询目标地域的实际结果再确定 `PlanId` 与 `ImageId`，不按 ID 猜测配置，也不直接复用其他地域的选择；只使用 `ListImages` 返回的 SWAS `ImageId`，不把教程中的旧版本或示例 ID 当成当前可用值。

## 查询方法与字段解读

### 查询目标地域的套餐

```python
aliyun_api(product="SWAS-OPEN", action="ListPlans", region_id="<目标地域>")
```

根据套餐字段筛选配置，保留对应的 `PlanId`、价格及币种。套餐列表描述规格和参考价格，不代表已经完成库存或创建可行性检查。某类套餐（如多公网 IP 型、上一代）在目标地域是否提供，以本查询的实际返回和官方套餐说明为准；五类套餐类型的语义与选型条件见[套餐类型与公网 IP 选型](knowledge://clouds/aliyun/products/swas/plan-selection.md)。

### 查询目标地域的镜像

```python
aliyun_api(product="SWAS-OPEN", action="ListImages", params={
    "ImageType": "system"
}, region_id="<目标地域>")
```

`ImageType` 可选 `system`（系统镜像）、`app`（应用镜像）或 `custom`（自定义镜像）；根据镜像的 `Platform`、名称和描述匹配套餐平台与应用依赖。

### 套餐字段解读与价格口径

- 比较套餐时关注 `Core`、`Memory`、`DiskSize`、`DiskType`、`Bandwidth`、`Flow`、`SupportPlatform`、`OriginPrice`。`OriginPrice` 是字符串金额，`SupportPlatform` 是 JSON 数组形式的字符串；`Flow` 缺失时不推断为零流量或无限流量，结合当前套餐说明判断。
- `ListPlans.OriginPrice` 是套餐包月参考价，不等于最终总价；年付折扣、活动优惠和额外数据盘会改变费用。比较价格时保持地域、套餐、购买时长、数量与费用范围一致。

完整字段以[ListPlans](https://help.aliyun.com/zh/simple-application-server/developer-reference/api-swas-open-2020-06-01-listplans)与[ListImages](https://help.aliyun.com/zh/simple-application-server/developer-reference/api-swas-open-2020-06-01-listimages)为准。
