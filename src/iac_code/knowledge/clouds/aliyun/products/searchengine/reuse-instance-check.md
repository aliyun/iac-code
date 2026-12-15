# 复用适用性判断（DATASOURCE::SearchEngine::Instances）

返回[产品入口](knowledge://clouds/aliyun/products/searchengine/searchengine.md)。本页承接入口「跨栈复用或盘点已有实例」分支中「查到不等于适合复用」的核对细节；如何声明数据源、取输出与刷新见[查询与输出引用](knowledge://clouds/aliyun/products/searchengine/query-instances.md)，核对不通过时的新建路径见[新建实例](knowledge://clouds/aliyun/products/searchengine/create-instance.md)，已建实例改配置见[配置迁移](knowledge://clouds/aliyun/products/searchengine/migrate-instance-config.md)。

## 何时采用

已按 `InstanceId` 或 `ResourceGroupId` 查到实例、准备跨栈接入前，先做本页核对。`InstanceIds` 只有 ID 列表，不足以判断适用性；须读取 `Instances` 详情列表的对应字段，字段含义以[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-searchengine-instances#concept-5dc1ec6)返回数据说明为准。

## 核对顺序

先做硬性排除，再核对匹配度，全部通过才复用；任一项不满足即改走[新建实例](knowledge://clouds/aliyun/products/searchengine/create-instance.md)，不要靠修改已有实例迁就调用方（实例属性必填且不允许更新）。

- `InDebt` 返回 String，官方语义 `true` 已过期、`false` 未过期；比较勿把字符串当布尔值，返回 `true` 的实例不直接接入业务。
- `LockMode` 官方仅说明「锁定类型」，未给出取值枚举；核实表示实例被锁定则不接入，未核实前不得臆造枚举或校验白名单，仍不确定按不适合复用处理并在产品侧确认原因。
- `Status` 官方仅说明「实例状态」，取值枚举未核实；确认实例可正常服务后再接入，勿把 `InDebt`/`LockMode` 的结论套到 `Status` 上，也不要虚构「运行中」等可用值。
- `Network` 须满足调用方环境的连通要求（实例部署在 VPC 内），`Spec` 须满足索引规模、查询并发、延迟与容量规划，不满足会造成连接或性能故障。
- `ChargeType` 返回值 `Postpay` 表示后付费（按量付费），复用前确认符合成本预期；属性表文字与返回值大小写不同，不能混写；创建输入的常见写法与参数 `AllowedValues` 的完整枚举取舍见[新建实例](knowledge://clouds/aliyun/products/searchengine/create-instance.md)。
- `CreateTime`/`UpdateTime` 按 ISO8601 UTC 时间 `yyyy-MM-ddTHH:mm:ssZ` 表示，用于追溯，勿按本地时间解析。

## 易错边界

- 核对是交付前的人工或外部流程，不要默认在模板中对 `Instances` 输出加 `Condition`/`Fn::If` 自动分支；模板条件以调用方输入参数为准，用于控制资源与输出是否启用。
- 未核实的 `Status`/`LockMode` 取值不要写成完整枚举或校验白名单；补值前先用官方文档或 `GetResourceType` 复核。
- 已建实例确需调整节点、规格、存储、网络、账号或计费时，见[配置迁移](knowledge://clouds/aliyun/products/searchengine/migrate-instance-config.md)。
