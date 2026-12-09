# 关联 AnalyticDB 集群并核对账号配置

本页是 [AnalyticDB MySQL 版产品入口](knowledge://clouds/aliyun/products/adb/adb.md) 的集群依赖与核对专题，适用于 `ALIYUN::ADB::Account` 与 `ALIYUN::ADBLake::Account`。账号类型、命名、密码、引擎与更新行为见[为 AnalyticDB 集群创建数据库账号](knowledge://clouds/aliyun/products/adb/adb-account.md)。

## 复用已有集群还是同栈创建

- 复用已有集群（常见做法）：集群 ID 由调用方以 String 参数传入，账号写 `"DBClusterId": {"Ref": "<集群ID参数>"}`。前提是集群确实存在，且形态与账号资源匹配——数仓版集群配 `ALIYUN::ADB::Account`，湖仓版集群配 `ALIYUN::ADBLake::Account`。模板本身不校验集群是否存在，形态或 ID 错误只在部署时暴露。
- 同栈创建集群：在同一模板声明集群资源，账号的 `DBClusterId` 引用该资源经核实可返回集群 ID 的 `Ref` 或 `Fn::GetAtt` 表达式，ROS 据此形成隐式依赖，不必再写显式依赖。集群资源的类型名与可用输出本页未覆盖，先查官方 schema 再写，不虚构类型或输出属性。
- 两种方式下账号资源都不创建集群，也不能脱离集群独立存在；同一集群下多个账号就是多个账号资源共用同一 `DBClusterId` 来源。

## 引用写法与条件创建

- 账号属性都是 `Properties` 下的平铺 string 字段，没有嵌套配置对象或列表项；不要按 API/SDK 参数结构推断 ROS 层级。
- `Ref` 的合法目标是已声明资源、已声明参数或官方支持的 ROS 伪参数；`Fn::GetAtt` 写作 `{"Fn::GetAtt": ["<已声明资源逻辑ID>", "<属性名>"]}`，属性必须在该资源可用输出列表内（清单见账号专题），参数与伪参数不能作为被取属性的对象。两个运算符的合法目标集合分别适用，不得混同。
- 按环境决定是否创建账号时，在 `Conditions` 中用 `Fn::Equals` 等函数声明条件，账号资源与对应输出引用同一条件名；未被任何资源引用的条件也可按需声明。这是 ROS 通用能力（见 [ROS 原生模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)），不是 ADB 的产品限制。
- 用户以文字指定的资源模式、版本或规格要落实到对应 ROS 属性，即使等于服务默认值也显式写入。

湖仓版账号的最短属性片段（五个必填项均可引用参数，也可按用户要求写字面枚举值；逻辑 ID 与参数名以任务指定为准）：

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

## 交付前核对（产品侧）

- 资源类型与集群形态一致，必填属性按资源类型齐全。
- 枚举值逐字匹配 `AllowedValues`（`AccountType`：`Normal` / `Super`；湖仓版 `Engine`：`AnalyticDB` / `Clickhouse`）；账号名与密码满足对应资源的长度、字符与类别规则。
- 每个 `Ref` 目标都已声明，每个 `Fn::GetAtt` 的属性都在该资源可用输出内；资源与输出引用的 `Condition` 已在 `Conditions` 中声明。
- 集群 ID 来源明确：参数传入还是同栈资源引用，表达式指向真实存在的目标。
- 密码类参数 `NoEcho: true`，模板中没有硬编码凭据。
- 字段被截断或条件必填不确定时，按主入口的核实顺序确认后再写，不凭记忆补齐。JSON 可解析、模板格式版本、逻辑 ID 逐字保留等通用检查见 [ROS 原生模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。

## 易错边界

- 把 `Engine`、`RamUser` 加到 `ALIYUN::ADB::Account`，或把湖仓版的必填性套到数仓版账号上。
- 对湖仓版账号 `Fn::GetAtt` `DBClusterId` 或 `AccountType`。
- 用账号资源代替集群资源，或假定创建账号会顺带创建集群。
- 只操作目标账号资源：不据本页约束删除模板中其他既有资源，不主动添加用户未要求的资源、参数或输出。
- 把 `GetResourceType` 临时不可用、文档搜索 DNS 解析失败当成产品能力缺失（重试与降级见主入口）。
