# SelectDB 实例常见故障与配置排查

本专题适用于 `ALIYUN::SELECTDB::DBInstance` 的创建报错、配置绑定错误、栈更新失败和创建后连接失败排查。字段枚举、付费方式合法组合、网络准备和规格约束见[规划并创建 SelectDB 实例](knowledge://clouds/aliyun/products/selectdb/create-instance.md)；密码、白名单、连接输入与输出属性见[配置 SelectDB 访问与连接](knowledge://clouds/aliyun/products/selectdb/configure-access.md)。产品入口与首查项见[云数据库 SelectDB 版](knowledge://clouds/aliyun/products/selectdb/selectdb.md)。

## 创建报错分诊

- **付费方式组合类错误**：先确认 `ChargeType` 无拼写或引用绑定错误，再按官方条件核对 `Period` 与 `UsedTime` 是否缺失、多余或类型错配，并核对周期与购买时长组合；条件与合法组合见[规划并创建 SelectDB 实例](knowledge://clouds/aliyun/products/selectdb/create-instance.md)。无误后再查网络归属、可用区、规格可售、缓存范围、权限与配额。
- **网络与可用区类错误**：先核对 `VpcId`、`VSwitchId`、`ZoneId` 的真实关系；具体条件见[规划并创建 SelectDB 实例](knowledge://clouds/aliyun/products/selectdb/create-instance.md)。非空字符串、模板可解析或网络资源同栈创建，都不能替代归属关系核对。
- **规格、版本与缓存类错误**：先确认目标地域、可用区和引擎版本下 `DBInstanceClass` 可售，再核对 `CacheSize` 范围与 `EngineVersion` 来源差异；约束见[规划并创建 SelectDB 实例](knowledge://clouds/aliyun/products/selectdb/create-instance.md)。

同栈网络先查被引用资源是否已声明、引用是否形成预期依赖，并按各自官方 schema 核对 CIDR、可用区和返回值；复用已有网络时不要为修复引用形式重复创建，应先修正 ID 或可用区错配。

## 创建后连接失败

连接失败不要只看连接地址是否返回，按以下边界分别确认：

1. 实例状态：实例未进入可用状态前，连接地址、白名单和网络路径正常也无法连接。
2. 白名单：访问来源是否在 `SecurityIPList` 或实例当前白名单内；上限与配置方式见[配置 SelectDB 访问与连接](knowledge://clouds/aliyun/products/selectdb/configure-access.md)。
3. 网络路径：客户端与实例是否可互通，交换机、路由、安全组或云网络策略按各自官方规则核对。
4. 凭据与账号：核对账号名和密码约束；连接地址的输入属性与输出属性不要混用。

获得连接地址输出只说明模板读取到返回值，不等于网络、白名单、实例状态或认证已验证成功。

## 输入绑定与输出引用错误

若报错指向输入参数、类型或输出，先按本资源核对，不要先改网络或计费：

- 资源 `Type` 未解析、校验不识别或拼写被质疑时，先逐字符核对类型名：固定为 `ALIYUN::SELECTDB::DBInstance`，`SELECTDB` 为全大写；按产品名混合大小写的 `ALIYUN::SelectDB::DBInstance` 和 URL 路径中的小写 `selectdb` 都不是合法类型名，不要按产品名、URL 或其他数据库产品的写法重新大小写。
- 先核对调用方资源声明句主语〈名称〉是否已原样作为资源逻辑 ID 落在 `Resources` 中，句右「〈产品〉的〈资源〉」只是类型指代，未被误作逻辑 ID 或参数前缀；参数命名、属性参数引用与 `Fn::GetAtt` 第一元素的绑定规则见[规划并创建 SelectDB 实例](knowledge://clouds/aliyun/products/selectdb/create-instance.md)。
- 逐项确认该实例必填属性绑定的是调用方为这个 SelectDB 实例提供的输入，参数与输出引用没有混入另一资源；不要把另一资源、另一模板或流程控制参数误当作本资源属性，被绑定参数的类型按[规划并创建 SelectDB 实例](knowledge://clouds/aliyun/products/selectdb/create-instance.md)的字段类型核对。
- 类型或输出错误时，分别核对创建资源 `Fn::GetAtt` 支持的输出属性与只读查询接口返回字段；输出清单、输入连接地址与输出的辨析见[配置 SelectDB 访问与连接](knowledge://clouds/aliyun/products/selectdb/configure-access.md)。

## 栈更新失败分诊

修改既有实例的规格、缓存、密码、白名单等属性后发起栈更新失败，或被提示属性不支持更新时，这不是靠重试、补参数或改引用能修复的创建类错误：先对照官方资源定义逐属性核对“允许更新”列，再按[迁移 SelectDB 实例配置并保护既有实例](knowledge://clouds/aliyun/products/selectdb/migrate-configuration.md)确认失败后的实例状态核对、产品侧变更途径与更换实例的迁移顺序；不要为让更新通过而开启替换更新或移除既有保护，也不要对在用实例反复重试更新。

## 查证顺序与复核边界

- 先按[产品入口](knowledge://clouds/aliyun/products/selectdb/selectdb.md)症状规则确定首查项与要读的专题，不切换到另一产品的规则。
- 固定字段、条件或输出缺失、冲突或存疑时，先查当前 [ROS 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-selectdb-dbinstance)，仍需元数据交叉核对时才调用 ROS `GetResourceType` 并指定 `ResourceType=ALIYUN::SELECTDB::DBInstance`；动态规格用 `DescribeAllDBInstanceClass`。
- 文档或 API 元数据查询临时失败时，短暂等待后原样重试同一次查询一次；仍失败则把该事项保留为未确认并报告临时失败，不要据此认定接口或资源不支持，也不要改查其他字段、其他资源或放宽约束。
- 写入或转写模板后，回读不是打印浏览：把 `Type` 等关键标识符与已核实值逐字符比对（含大小写）；思考、草稿或知识页中拼写正确，不代表写出的文件和最终答复一致，以回读比对结果为准。本地 JSON 解析、字段及引用检查只支持语法和静态结构结论，不等同于 ROS `ValidateTemplate`，也不能证明网络关系、规格库存、权限、配额、部署结果或运行时连接正常。复核时区分创建属性、更新属性和只读查询字段。
- 仍不能核实时，把事项保留为未确认，不得用记忆、截断摘要或另一产品的规则替代。
- 摘录只给出部分取值时，只能作为常见示例，不能扩展成完整枚举或校验白名单。
