# 管理多账号聚合审计的账号组（ALIYUN::Config::Aggregator）

返回[配置审计（Config）产品入口](knowledge://clouds/aliyun/products/config/config.md)。

`ALIYUN::Config::Aggregator` 声明配置审计账号组，定义多账号聚合审计的成员账号范围；聚合是 Config 服务侧能力，不需要把成员账号的资源逐一搬进当前账号。属性与输出的完整定义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-config-aggregator)。

## 账号组类型选型

- `CUSTOM`（默认值）：自定义账号组，用 `AggregatorAccounts` 手工指定成员账号。
- `RD`：全局账号组，`AggregatorAccounts` 可为空，表示资源目录内全部账号，适合成员随资源目录自动变化的企业；留空是合法语义，不是漏配。
- `FOLDER`：文件夹账号组，按资源夹圈定成员，必须设置 `FolderId`（可多个，英文逗号分隔）；缺 `FolderId` 属条件必填缺失。`FOLDER` 取值与 `FolderId` 条件必填以 ROS schema 为准（`AggregatorType` 的 AllowedValues 为 `RD`/`CUSTOM`/`FOLDER`）。
- `AggregatorType` 不允许更新，变更类型需重建账号组。

## 成员账号写法

CUSTOM 账号组用 `AggregatorAccounts`（list）逐个指定成员：每个成员必须给出 `AccountId`（数字）与 `AccountName`；`AccountType` 可选，仅支持 `ResourceDirectory`（资源目录）。嵌套字段以[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-config-aggregator)为准。

## 复用已有账号组还是同栈新建

- 已有账号组能满足审计范围时，不要在模板里再声明 `ALIYUN::Config::Aggregator`：ROS 声明会新建账号组，而不是引用既有的那个；此时模板只交付规则或其他资源。
- 需要把账号组和规则一起交付时，在同一模板分别声明两者，输出分别取 `AggregatorId` 与 `ConfigRuleId`。`AggregatorId` 是后续在 Config 侧按账号组继续配置时的标识，ROS 的 Rule 资源没有接收它的属性。

## 与合规规则的关系

- Aggregator 与 Rule 的 schema 互不包含引用对方 ID 的属性：二者相互独立，可在同一模板中分别声明，没有内在的创建顺序依赖，聚合审计不通过 ROS 属性引用表达。
- 不得凭字段名、产品概念或 API/SDK 参数推断二者存在属性级引用或隐含依赖；需要显式关联或先后顺序时，先查官方 schema 确认，再考虑 `DependsOn` 等通用机制。

## 输出与易错边界

- 输出属性仅 `AggregatorId`（账号组 ID），`Fn::GetAtt` 不得使用其他属性名。最短局部片段（占位符）：

```json
{"Fn::GetAtt": ["<账号组逻辑ID>", "AggregatorId"]}
```
