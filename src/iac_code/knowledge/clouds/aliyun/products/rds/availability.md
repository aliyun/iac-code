# 查询可售资源与变配目标

新建实例的整体依赖见[新建实例与同栈依赖](knowledge://clouds/aliyun/products/rds/create-instance.md)。

## 新建前查询可售组合

确定地域、引擎与版本等业务约束后，使用 `DescribeAvailableZones` 查询 RDS 可用区资源。先明确 `RegionId`、`Engine`，再按目标引擎文档使用 `ZoneId`、`EngineVersion`、`Category` 等条件缩小范围。返回的 `AvailableZones` 按可用区组织支持的引擎、版本、系列和存储类型，可用于排除当前地域不可用的组合。[API 说明](https://help.aliyun.com/zh/rds/developer-reference/api-rds-2014-08-15-describeavailablezones)

该接口不是具体规格、价格和最终购买结果的统一目录。得到候选组合后，还需结合[RDS 产品选型](https://help.aliyun.com/zh/rds/product-overview/purchase-guide)、对应引擎规格文档和实际购买页确认 `DBInstanceClass`。RDS PostgreSQL 的对应 API 页面另提示，购买页实际售卖策略和部分参数取值可能不同，应以购买页为准。[PostgreSQL 限制](https://help.aliyun.com/zh/rds/apsaradb-rds-for-postgresql/api-rds-2014-08-15-describeavailablezones-postgresql)

## 变更既有实例规格与存储

`DescribeAvailableClasses` 用于查询 RDS 实例可变更的规格及存储空间等信息，适合既有实例变配前确认目标，不能替代新建前的可用区资源查询。[API 说明](https://help.aliyun.com/zh/rds/developer-reference/api-rds-2014-08-15-describeavailableclasses)

当前官方请求参数表将 `RegionId`、`ZoneId`、`InstanceChargeType`、`Engine`、`EngineVersion`、`DBInstanceStorageType`、`Category` 标为必填，应使用目标实例的实际上下文。`DBInstanceId` 虽标为可选，操作目标明确时应提供；查询只读实例时必须传入 `CommodityCode`。实例属性返回多可用区时，`ZoneId` 不能原样沿用多可用区标识，应按 API 说明转换为单一可用区 ID。

返回的 `DBInstanceClasses` 包含 `DBInstanceClass` 和 `DBInstanceStorageRange`；存储范围可包含 `MinValue`、`MaxValue`、`Step`。目标规格须出现在本次结果中，目标存储须处于返回范围并符合步长，同时仍要核对实例的其他变配限制和业务影响。

## 查询顺序与易错边界

1. 固定应用兼容的引擎与版本、合规地域、容灾目标和网络边界，不为获得非空结果而放弃不可妥协的条件。
2. 新建查 `DescribeAvailableZones`，既有实例变配查 `DescribeAvailableClasses`；需要当前实例属性时，先走[既有实例查询](knowledge://clouds/aliyun/products/rds/existing-instance.md)或对应实例详情 API。
3. 确认候选组合后再映射到 `ZoneId`、`DBInstanceClass`、`DBInstanceStorageType` 等部署值，并核对创建或变更资源的当前 schema。
4. 空结果不等于参数非法或全网无库存。先检查地域和筛选条件是否过窄，再仅调整业务上可变更的条件；一次查询结果不能外推到其他地域、可用区或实例。
5. 若已经发起规格变更，后续查询失败不能证明变更未执行，应先读取实例和任务状态，避免重复操作。

控制台产品名称与 API 的 `Category` 代码、可用区名称与可用区 ID、引擎显示名称与 API 代码不能直接混用。`MySQL`、`8.0`、`cloud_essd`、`HighAvailability`、`bards` 等只能作为官方文档中的常见示例，不能组成完整白名单。云 API 与 ROS 元数据回答不同问题：动态可售或变配信息查产品 API，资源输入、条件约束和输出查对应 ROS schema。
