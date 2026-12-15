# 关联 AnalyticDB 集群并核对账号配置

本页是 [AnalyticDB MySQL 版产品入口](knowledge://clouds/aliyun/products/adb/adb.md) 的集群依赖与核对专题，适用于 `ALIYUN::ADB::Account` 与 `ALIYUN::ADBLake::Account`。账号类型、命名、密码、引擎与更新行为见[为 AnalyticDB 集群创建数据库账号](knowledge://clouds/aliyun/products/adb/adb-account.md)。

## 复用已有集群还是同栈创建

- 复用已有集群（常见做法）：集群 ID 由调用方以 String 参数传入，账号写 `"DBClusterId": {"Ref": "<集群ID参数>"}`。前提是集群确实存在，且形态与账号资源匹配——数仓版集群配 `ALIYUN::ADB::Account`，湖仓版集群配 `ALIYUN::ADBLake::Account`。模板本身不校验集群是否存在，形态或 ID 错误只在部署时暴露。
- 同栈创建集群：在同一模板声明集群资源，账号的 `DBClusterId` 引用该资源经核实可返回集群 ID 的 `Ref` 或 `Fn::GetAtt` 表达式，ROS 据此形成隐式依赖，不必再写显式依赖。集群资源的类型名与可用输出本页未覆盖，先查官方 schema 再写，不虚构类型或输出属性。
- 两种方式下账号资源都不创建集群，也不能脱离集群独立存在；同一集群下多个账号就是多个账号资源共用同一 `DBClusterId` 来源。

## 引用写法与条件创建

- 账号属性都是 `Properties` 下的平铺 string 字段，没有嵌套配置对象或列表项；不要按 API/SDK 参数结构推断 ROS 层级。
- 排查输入参数时，逐属性核对调用方的明确绑定，尤其确认账号名等业务属性没有误用环境/交付开关或另一资源的输入；参数类型按所绑定属性的资源定义核实。未判错的参数保持调用方既有命名、类型与绑定，不为统一风格改名或换绑。
- `Ref` 的合法目标是已声明资源、已声明参数或官方支持的 ROS 伪参数；`Fn::GetAtt` 写作 `{"Fn::GetAtt": ["<已声明资源逻辑ID>", "<属性名>"]}`，属性必须在该资源可用输出列表内（清单见账号专题），参数与伪参数不能作为被取属性的对象。两个运算符的合法目标集合分别适用，不得混同。
- 按环境决定是否创建账号时，在 `Conditions` 中用 `Fn::Equals` 等函数声明条件，账号资源与对应输出引用同一条件名；未被任何资源引用的条件也可按需声明。这是 ROS 通用能力（见 [ROS 原生模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)），不是 ADB 的产品限制。

湖仓版账号的最短属性片段（五个必填项均可引用参数，也可按明确需求写字面枚举值）：

```json
"Properties": {
  "AccountName": {"Ref": "AccountName"},
  "AccountPassword": {"Ref": "AccountPassword"},
  "AccountType": {"Ref": "AccountType"},
  "DBClusterId": {"Ref": "ClusterId"},
  "Engine": {"Ref": "Engine"}
}
```

数仓版场景改用 `ALIYUN::ADB::Account`：保留 `AccountName`、`AccountPassword`、`DBClusterId`，去掉 `Engine`，`AccountType` 仅按需填写。输出最短形如 `{"Fn::GetAtt": ["<账号资源逻辑ID>", "AccountName"]}`，两类资源均可取该属性。

## 参数层校验与敏感输入

- 账号密码参数设置 `NoEcho: true`，避免明文回显，模板中不出现硬编码凭据。
- 需要尽早拦截不合规输入时，可在账号名、密码参数定义内加与资源 schema 一致的 `MinLength` / `MaxLength` / `AllowedPattern`（如湖仓版账号名 `MinLength: 2`、`MaxLength: 16`、`AllowedPattern: ^[a-z][a-z0-9_]{0,14}[a-z0-9]$`，密码 `MinLength: 8`、`MaxLength: 32`）。这是可选的参数层校验，不替代资源侧约束，取值以对应资源官方 schema 为准（[湖仓版 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adblake-account)），不得自行发明或放宽规则。
- ADB 账号类参数（账号名、密码、集群 ID、引擎等）没有已核实的 `AssociationProperty` 取值，不得臆造；需要时按[模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)查询官方文档，无法确认时在交付说明中写明。

## 常见配置故障怎么排查

- **创建时提示属性缺失或取值无效**：确认资源类型与集群形态一致，并按该类型补齐必填项；`AccountType` 仅用 `Normal` / `Super`，湖仓版 `Engine` 仅用 `AnalyticDB` / `Clickhouse`。账号资源不会顺带创建集群，不能用账号资源代替集群资源。
- **账号名或密码不合规**：按目标资源自身规则核对长度、字符与类别；湖仓版密码只通过长度校验时，继续按账号专题核对字符类别和特殊符号集合，不把湖仓版约束套给数仓版。
- **输出或引用报错**：确认每个 `Ref` 目标已声明且绑定正确，每个 `Fn::GetAtt` 的属性都在该资源可用输出内；湖仓版账号不能取 `DBClusterId` 或 `AccountType`，可用输出差异见账号专题。
- **资源或输出启停不符合业务条件**：核对资源与输出引用的 `Condition` 已在 `Conditions` 中声明；两者需要同时启用时，应引用同一个业务条件，不能只修正其中一处。
- **更新既有模板**：只修改已确认错误的资源类型、参数类型、属性绑定或条件引用；其余参数、账号属性、条件定义、输出及同栈其他资源保持原配置，不因本次排错而改名、换绑或删除。账号字段能否原地更新见账号专题。
- **字段依据不足**：按主入口的资料核对边界查询目标资源自身定义，不从另一 Account 类型类推。
