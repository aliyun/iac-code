# 按域名开启 WAF 日志采集

返回 [Web应用防火墙（WAF）产品入口](knowledge://clouds/aliyun/products/waf/waf.md)。

本页适用于使用 `ALIYUN::WAF::LogServiceEnable`，为已添加到 WAF 的指定域名开启日志采集，以支持审计与攻击排查。资源用途、属性、更新约束和输出依据[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-waf-logserviceenable)。

## 采用条件与资源依赖

- 该资源由栈执行“开启指定域名日志采集”的配置动作，不是只读查询，也不负责购买实例或接入域名。只查询实例或域名信息时，不要为了读取数据而声明它。
- 已购 WAF 实例、目标域名已添加到该实例是前置条件。`InstanceId`（String，必填）可用 `DescribeInstanceInfo` 查询核实；该 API 只确认输入，不能替代 ROS 的开启动作。`Domain`（String，必填）必须填该实例侧已添加的域名名称，取得实例 ID 或通过参数校验都不会自动满足此前提。
- 复用已有实例时，由既有实例的实例 ID 标识目标；同栈新建 WAF3 实例时，可从实例资源实际支持的 `InstanceId` 输出引用，并建立所需创建依赖。不要填实例名称或资源逻辑 ID。若同栈还负责域名接入，必须先保证域名接入完成，再执行本资源；仅声明顺序或引用实例 ID，不能证明域名已添加。
- 两项属性的“允许更新”均为**否**。更新既有模板时仍需保留两项必填属性；需要更换实例或域名时，不要假定能原地修改，先按官方资源文档或 ROS `GetResourceType` 核对栈变更与替换影响。

新建实例的选型见[WAF 3.0 实例购买与计费选择](knowledge://clouds/aliyun/products/waf/waf-instance-purchase.md)，存量旧版实例维护见[旧版 WAF 实例模板维护](knowledge://clouds/aliyun/products/waf/waf-legacy-instance.md)。

## 与实例级日志配置的区别

`ALIYUN::WAF3::Instance` 的 `LogService` 是实例级日志服务开关，`LogStorage` 是日志存储容量；二者不能证明某个域名的采集已开启，也不能替代本资源。容量选择见[WAF 3.0 防护模块与容量扩展](knowledge://clouds/aliyun/products/waf/waf-protection-capacity.md)；保留时长是另一种语义，不由开关或容量证明，旧版 `LogTime` 迁往 WAF 3.0 的延续决策见[旧版 WAF 日志保留时长迁移核对](knowledge://clouds/aliyun/products/waf/waf-legacy-log-retention-migration.md)。本资源与旧版 `ALIYUN::WAF::Instance` 也是不同资源类型，命名空间相同不代表属性通用，不要复制旧版实例的 `WafLog`、`LogStorage`、`LogTime` 等输入。

## 输入与输出边界

- `InstanceId` 与 `Domain` 均为必填 String：前者标识已购 WAF 实例，后者标识已添加到该实例的域名。不要用资源类型短名、实例名称或其他资源的输入代替这两个官方属性名。
- 官方资源定义对本资源的 `Fn::GetAtt` 仅列出 `InstanceId` 与 `Domain`。需要实例 ID 时使用 `{"Fn::GetAtt": ["<日志采集资源>", "InstanceId"]}`；需要域名时同理使用 `Domain`。输出必须指向本资源，不能改为资源自身 `Ref`、直接回显输入参数或另一资源的返回属性。
- 不要虚构 `LogService`、`LogStorage`、日志库、日志项目或采集状态等输出。`InstanceId` 与 `Domain` 只标识操作目标，不表示采集状态或日志已经写入。
- 资源受条件控制时，依赖该资源的 Output 也应使用同一条件，避免在未创建资源的分支中保留无效引用；条件未满足时，不能认定域名采集已经开启。

## 计费与核对边界

官方资源正文未列出本资源的独立计费属性，不应据此推断免费或无新增费用；实例级日志服务与存储容量按其实际计费规则另行核对。完整属性定义与可运行示例见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-waf-logserviceenable)；未覆盖字段可用 ROS `GetResourceType`（`ResourceType` 传完整类型名）核对。WAF OpenAPI 动作元数据不能替代 ROS schema 来推断 `Properties` 或 `Fn::GetAtt`。
