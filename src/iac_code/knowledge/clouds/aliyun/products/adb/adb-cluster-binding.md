# 关联 AnalyticDB 集群并核对账号配置

本页是 [AnalyticDB MySQL 版产品入口](knowledge://clouds/aliyun/products/adb/adb.md) 的集群依赖与核对专题，适用于 `ALIYUN::ADB::Account` 与 `ALIYUN::ADBLake::Account`。必填与可用输出清单见主入口核心选型；账号类型、命名、密码与引擎见[为 AnalyticDB 集群创建数据库账号](knowledge://clouds/aliyun/products/adb/adb-account.md)；允许更新矩阵与存量变更保护见[变更 AnalyticDB 账号配置与换集群迁移](knowledge://clouds/aliyun/products/adb/adb-account-change.md)。

## 复用已有集群还是同栈创建

- 复用已有集群（常见做法）：集群 ID 由调用方以 String 参数传入，账号写 `"DBClusterId": {"Ref": "<集群ID参数>"}`。前提是集群确实存在，且形态与账号资源匹配——数仓版集群配 `ALIYUN::ADB::Account`，湖仓版集群配 `ALIYUN::ADBLake::Account`。模板本身不校验集群是否存在，形态或 ID 错误只在部署时暴露。
- 同栈创建集群：在同一模板声明集群资源，账号的 `DBClusterId` 引用该资源经核实可返回集群 ID 的 `Ref` 或 `Fn::GetAtt` 表达式，ROS 据此形成隐式依赖，不必再写显式依赖。集群资源的类型名与可用输出本页未覆盖，先查官方 schema 再写，不虚构类型或输出属性。
- 两种方式下账号资源都不创建集群，也不能脱离集群独立存在；同一集群下多个账号就是多个账号资源共用同一 `DBClusterId` 来源。

## 引用写法与条件创建

- 账号属性都是 `Properties` 下的平铺 string 字段，没有嵌套配置对象或列表项；不要按 API/SDK 参数结构推断 ROS 层级。
- `Ref` 的合法目标是已声明资源、已声明参数或官方支持的 ROS 伪参数；`Fn::GetAtt` 写作 `{"Fn::GetAtt": ["<已声明资源逻辑ID>", "<属性名>"]}`，属性必须在该资源可用输出列表内（清单见主入口核心选型，最短写法见账号专题），参数与伪参数不能作为被取属性的对象。两个运算符的合法目标集合分别适用，不得混同。
- 按环境决定是否创建账号时，在 `Conditions` 中用 `Fn::Equals` 等函数声明条件，账号资源与对应输出引用同一条件名；未被任何资源引用的条件也可按需声明。这是 ROS 通用能力（见 [ROS 原生模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)），不是 ADB 的产品限制。
- 用户以文字指定的资源模式、版本或规格要落实到对应 ROS 属性，即使等于服务默认值也显式写入。

## 参数层校验与敏感输入

- 账号密码参数设置 `NoEcho: true`，避免明文回显，模板中不出现硬编码凭据。
- 默认不加参数层校验：调用方未点名取值限制、校验规则时，账号名、密码、账号类型、引擎、集群 ID 等参数定义只写 `Type` 与点名项（如 `NoEcho`），不把资源 schema 的 `AllowedValues`、`MinLength` / `MaxLength` / `AllowedPattern` 自动搬进 `Parameters`。需求明确要求仅写点名字段时，未点名的取值限制同样是多写；资源侧仍按 schema 与部署校验取值，参数层少写不等于放宽产品约束。
- 需要尽早拦截不合规输入、且调用方点名时，才在参数定义内加与资源 schema 一致的 `MinLength` / `MaxLength` / `AllowedPattern` / `AllowedValues`，取值照账号专题的命名、密码与引擎规则及对应资源官方 schema（[湖仓版 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adblake-account)）填写；调用方点名具体取值或顺序时以其为准，不得自行发明或放宽规则。
- 参数的必填性由「不设 `Default`」表达：用户未传值且无默认值时 ROS 会报错。`Required` 只决定控制台前端是否展示必填标记，并不参与参数校验（[ROS 参数属性说明](https://help.aliyun.com/zh/ros/user-guide/overview-10)），不能用它代替「无默认值」来表达必填。
- ADB 账号类参数（账号名、密码、集群 ID、引擎等）没有已核实的 `AssociationProperty` 取值，不得臆造；需要时按[模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)查询官方文档，无法确认时在交付说明中写明。

## 交付核对（产品侧）

- 只操作目标账号资源：不删除其他既有资源，不添加未要求的资源、参数或输出；属性只写必填、条件必填与任务点名的项，不主动补齐 `AccountDescription`、`RamUser` 等可选项；参数与输出定义只写任务点名的字段（类型、`NoEcho`、取值限制、引用表达式等），不附加未要求的 `Description`、`Label`、`Required`，未点名的 `AllowedValues` / `MinLength` / `MaxLength` / `AllowedPattern` 也不写——绑定与引用写对也不代表可以多写字段，无需为此另查通用模板规范。
- 资源类型与集群形态一致；必填集合按主入口核心选型，枚举、账号名与密码规则按账号专题逐项核对。
- 每个 `Ref` 目标已声明、每个 `Fn::GetAtt` 属性在该资源可用输出内；资源与输出引用的 `Condition` 已在 `Conditions` 声明；集群 ID 表达式指向真实存在的参数或同栈资源；密码类参数 `NoEcho: true`，模板中无硬编码凭据。
- 字段截断或条件必填不确定时按下方查证顺序确认后再写，不凭记忆补齐；JSON 可解析、模板格式版本、逻辑 ID 逐字保留等通用检查见 [ROS 原生模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。

### 查证顺序与临时故障

1. 先看主入口、两个专题与随任务提供的离线官方摘录。查证只针对当前需要写入或判断的具体约束；取值全部由调用方参数绑定、调用方未要求校验规则时，不必为未触及的字段约束额外抓取文档或调用 API。
2. 确需核实必填性、枚举取值、长度与字符约束（被截断或存在版本疑问）时，用 ROS `GetResourceType` 元数据（如 `aliyun_api_doc` 工具）核实目标资源类型；查证对象是具体资源类型的属性定义，产品级或接口级摘要不能替代。工具提示需要显式 API 版本时，先按官方资源文档或工具说明确认版本再传入；版本未核实不要猜，也不要把版本提示当成资源类型不存在。
3. 仍不清楚再查官方帮助文档搜索（如 `aliyun_doc_search`）或资源文档页（[数仓版](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adb-account#concept-0fd0543)、[湖仓版](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adblake-account)）。
4. `GetResourceType` 返回 "temporarily unavailable" 一类临时错误时，短暂等待后原样重试同一调用一次，仍失败则按临时故障如实报告；文档搜索出现 `Errno -3 Temporary failure in name resolution` 属临时网络故障，可重试或退回离线知识。两者都不代表 API、资源类型或产品能力不存在，也不得据此臆造字段。
5. 官方仍无法确认时，在交付说明中写明不确定项，不臆造属性名、枚举值、参数值或产品范围。

离线验证口径：本页与专题只支撑模板生成与离线核对，不宣称云端库存、权限、部署结果或运行时健康已验证。

## 易错边界

- 跨版本类比字段、必填性或输出：对照主入口核心选型与[账号专题](knowledge://clouds/aliyun/products/adb/adb-account.md)，不凭名称相近补字段。
- 用账号资源代替集群资源，或假定创建账号会顺带创建集群。
- 把换集群当成改 `DBClusterId` 的原地更新：会触发账号替换，存量业务迁移保护见[变更 AnalyticDB 账号配置与换集群迁移](knowledge://clouds/aliyun/products/adb/adb-account-change.md)。
