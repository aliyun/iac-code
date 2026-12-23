# SelectDB 实例常见故障与配置排查

适用于 `ALIYUN::SELECTDB::DBInstance` 的创建报错、绑定错误、栈更新失败与创建后连接失败，以及取值来源差异查证；无报错且取值已定的纯新建任务不读本页。字段、绑定与输出引用见[配置专题](knowledge://clouds/aliyun/products/selectdb/configure-instance.md)，规格与网络规划见[创建专题](knowledge://clouds/aliyun/products/selectdb/create-instance.md)，访问配置见[访问专题](knowledge://clouds/aliyun/products/selectdb/configure-access.md)，选型判据与路由见[产品入口](knowledge://clouds/aliyun/products/selectdb/selectdb.md)。

## 创建报错分诊

按症状确定首查项，字段约束一律回配置专题核对，规格与网络规划回创建专题，本页不重述：

- **输入参数、类型或输出引用类错误**：先按[配置专题](knowledge://clouds/aliyun/products/selectdb/configure-instance.md)「必填字段与参数接入」核对属性、类型与绑定，可用输出属性与连接地址输入/输出区分见该页「输出与条件创建」；核完仍不通过再按下列症状分诊。
- **付费方式组合类错误**：先确认 `ChargeType` 拼写与引用绑定，再按[配置专题](knowledge://clouds/aliyun/products/selectdb/configure-instance.md)「付费方式与购买时长」核对条件必填与合法组合；无误后再查网络归属、可用区、规格可售、缓存范围、权限与配额。
- **网络与可用区类错误**：先核对 `VpcId`、`VSwitchId`、`ZoneId` 的真实关系（条件见创建专题）；同栈网络先查被引用资源是否已声明、引用是否形成预期依赖，并按各自官方 schema 核对 CIDR、可用区与返回值；复用已有网络先修正 ID 或可用区错配，不为修复引用形式重复创建。
- **规格、版本与缓存类错误**：先按[创建专题](knowledge://clouds/aliyun/products/selectdb/create-instance.md)「规格、缓存与引擎版本」核对 `DBInstanceClass` 是否取自已核实档位映射（不是按规格名猜容量或自造规格串），再确认目标地域、可用区和引擎版本下可售，最后按下文核对 `CacheSize` 范围与 `EngineVersion` 来源差异。

## 创建后连接失败

连接失败不要只看连接地址是否返回，按以下边界分别确认：

1. 实例状态：未进入可用状态前，连接地址、白名单与网络路径正常也无法连接。
2. 白名单：访问来源是否在 `SecurityIPList` 或实例当前白名单内；上限与配置方式见访问专题。
3. 网络路径：客户端与实例是否可互通，交换机、路由、安全组或云网络策略按各自官方规则核对。
4. 凭据与账号：核对账号名与密码约束；连接地址的输入属性与输出属性不要混用。

获得连接地址输出只说明模板读取到返回值，不等于网络、白名单、实例状态或认证已验证成功。

## 栈更新失败分诊

修改既有实例属性后栈更新失败或被提示不支持更新时，不是重试、补参数或改引用能修复的创建类错误：先逐属性核对官方资源定义的“允许更新”列，再按[迁移专题](knowledge://clouds/aliyun/products/selectdb/migrate-configuration.md)确认失败后的实例状态、产品侧变更途径与更换实例的迁移顺序；不要为让更新通过而开启替换更新或移除既有保护，也不对在用实例反复重试更新。

## 取值来源差异与查证

只在取值缺失、冲突、动态可售，或需要可选属性、条件约束、更新支持时查当前[ROS 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-selectdb-dbinstance)；静态必填清单与创建输出以配置专题为准。

- **`EngineVersion`**：资源定义页摘录列 `3.0`、`4.0`，`GetResourceType` 摘要 `AllowedValues` 又含 `3.0`、`4.0`、`4.1` 并称默认 `4.1`；差异未确认前不固化为白名单，列表也不证明当前可创建或可售。
- **`UsedTime`**：摘要整体 `Range` 为 1–12、`Year` 描述另含 `4` 且截断，与资源定义页摘录不一致；未确认前不并入配置专题的合法组合，以完整官方资源定义页为准。
- **`CacheSize`**：摘要给出边界但未说明单位，与资源正文口径不一致；未确认前不自行标注单位，也不把摘要边界固化成校验白名单。
- **查证入口**：元数据交叉核对才调用 `GetResourceType` 并指定 `ResourceType=ALIYUN::SELECTDB::DBInstance`，动态规格用 `DescribeAllDBInstanceClass`。查证触发条件见[配置专题](knowledge://clouds/aliyun/products/selectdb/configure-instance.md)「查证入口与停止条件」。查询临时失败时保留未确认并说明该临时失败，不认定接口或资源不支持，也不放宽约束；临时失败不使配置专题已核实的必填清单、类型映射与输出失效。
- **复核边界**：摘录或样例只作常见示例，不扩展成完整枚举或校验白名单；未核实事项保留为未确认，不用记忆、截断摘要或另一产品规则替代；区分创建属性、更新属性与只读查询字段。本地校验边界见[创建专题](knowledge://clouds/aliyun/products/selectdb/create-instance.md)「校验边界」。
