# 关联 AnalyticDB 集群并核对账号配置

本页是 [AnalyticDB MySQL 版产品入口](knowledge://clouds/aliyun/products/adb/adb.md) 的集群依赖与配置排查专题，适用于 `ALIYUN::ADB::Account` 与 `ALIYUN::ADBLake::Account`；`ALIYUN::ADBLake::ResourceGroupAccountBinding` 的绑定专项见[将 AnalyticDB 湖仓版账号绑定到资源组](knowledge://clouds/aliyun/products/adb/adb-resource-group-account-binding.md)。先按主入口筛集群形态、操作目的与失败阶段；必填字段、可用输出与字段细则见[为 AnalyticDB 集群创建数据库账号](knowledge://clouds/aliyun/products/adb/adb-account.md)。

## 复用已有集群还是同栈创建

- 复用已有集群（常见做法）：集群 ID 由调用方以 String 参数传入，账号 `DBClusterId` 用 `Ref` 引用该参数；前提是集群存在且形态匹配，模板校验通过不代表云端集群已就绪。
- 同栈创建集群：账号 `DBClusterId` 引用集群资源可返回集群 ID 的 `Ref` 或 `Fn::GetAtt`，ROS 形成隐式依赖，不必写显式依赖。集群类型名与可用输出先查官方 schema，不虚构。
- 账号资源不创建集群，也不能脱离集群独立存在；多个账号共用同一 `DBClusterId` 来源。账号属性均为 `Properties` 下的平铺 string 字段，不按 API/SDK 参数结构推断层级。

## 绑定、条件与参数校验

- `Ref` 只能指向已声明资源、参数或官方伪参数，且语义与目标属性匹配；`Fn::GetAtt` 写作 `{"Fn::GetAtt": ["资源逻辑ID", "属性名"]}`，不能对参数或伪参数取属性。两个运算符的合法目标集合不混用。
- 输入参数报错时逐个资源核对调用方明确的输入绑定、其余参数的命名规则与下游引用，检查是否误用另一资源的输入或将启用开关顶替业务属性，再补查调用方指定的参数元数据。
- 启用开关只进入 `Condition`，不顶替业务属性；资源与对应输出引用表达同一启用语义的条件名，未被引用的条件也可按需声明。这是 ROS 通用能力，见[ROS 模板结构](https://help.aliyun.com/zh/ros/user-guide/template-structure)。
- `ROSTemplateFormatVersion` 是模板顶层必选的格式版本字段，官方当前版本号为 `2015-09-01`；新建或改写模板时保留该字段与取值，不要按资源 API、产品或示例版本改写成 `1.0` 等自造值，否则模板格式校验失败（[ROS 模板结构](https://help.aliyun.com/zh/ros/user-guide/template-structure)）。
- 外部输入必须在创建资源栈时提供时，参数省略 `Default`，以「无默认值的必填参数」表达必填，不靠添加额外元数据实现。参数元数据仅写调用方明确指定的项；未被点名的 `Required` 等字段不默认添加，也不当作必填校验或默认值使用。`Required` 的语义与校验效果不在本页已核实来源内，需时查[模板参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)。
- 账号密码参数设 `NoEcho: true`，不硬编码、不回显。资源侧枚举用于核对 `Properties` 中的资源属性取值；参数层 `AllowedValues` 只在调用方明确点名该参数并给出完整取值集合时写入，且不超出资源合法值。「属性须按 schema 取值」或属性表存在枚举，都不等于点名参数层限制，不要据此自动为参数补 `AllowedValues`、`MinLength`、`MaxLength` 或 `AllowedPattern`。
- 调用方要求前置拦截时，可在账号名、密码参数上写与目标 schema 一致的 `MinLength`、`MaxLength`、`AllowedPattern`；这只拦截输入，不替代资源侧约束。ADB 账号参数没有已核实的 `AssociationProperty`，需时查[模板参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)，不臆造。

## 更新与证据边界

- 更新失败先比对新旧模板定位真正变化的字段；不可更新字段按替换重建评估影响。账号字段清单见账号专题，资源组绑定的换账号与改绑分流见[将 AnalyticDB 湖仓版账号绑定到资源组](knowledge://clouds/aliyun/products/adb/adb-resource-group-account-binding.md)。
- 字段核对先用入口与专题中已核实、附官方来源的结论；类型、必填、更新列与输出已覆盖时直接采用，不为「再确认」重复检索或抓取同一官方页。仅摘录截断、依据不足或冲突时，先锁定目标资源类型，再读该类型官方 schema，并用 ROS `GetResourceType` 对照，仍不充分时查产品操作文档，冲突以官方定义为准。不把数仓版与湖仓版的能力互相补齐，已核实的创建前约束照常执行。
- 查询临时不可用时回退到已核实结论继续交付，不为同一已核实事实换检索工具重复求证，也不为未核实字段反复重试。未核实字段不据截断摘录推断，也不据此认定类型或能力不存在。
