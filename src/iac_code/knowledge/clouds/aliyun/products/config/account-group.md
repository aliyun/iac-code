# 组建多账号聚合审计账号组（ALIYUN::Config::Aggregator）

返回产品入口：[配置审计（Config）](knowledge://clouds/aliyun/products/config/config.md)。资源定义：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-config-aggregator>。

## 何时采用

需要把多个成员账号的配置审计数据集中到一个账号组查看和评估时，声明 `ALIYUN::Config::Aggregator`；只评估当前账号时不需要该资源。账号组是账号级长期资源，通常先于业务栈存在，复用与同栈新建的取舍见主入口。以下属性均直接位于该资源的 `Properties` 下。

必填：`AggregatorName`（string，账号组名称）、`Description`（string，账号组描述）。

## 先定成员账号来源（AggregatorType）

`AggregatorType`（string，可选）官方 schema 的 AllowedValues 为 `RD`、`CUSTOM`、`FOLDER`，默认值 `CUSTOM`；选型即选成员来源：

- `RD`（全局账号组）：聚合资源目录内全部账号，此时 `AggregatorAccounts` 可为空（摘录该句截断，完整语义以官方 schema 为准）。依赖账号已加入资源目录，适合企业已用资源目录统一组织成员、希望全量覆盖的场景。
- `FOLDER`（文件夹账号组）：按资源目录文件夹聚合，必须设置 `FolderId`。`FolderId`（string）可指定多个文件夹 ID，用英文逗号分隔；该条件句在离线摘录中被截断，完整条件以官方 schema 为准。
- `CUSTOM`（自定义账号组，服务默认值）：成员账号由 `AggregatorAccounts` 显式指定。

`AggregatorAccounts`（list，可选，完整路径 `Properties.AggregatorAccounts`）声明成员账号。列表项的嵌套字段结构离线摘录未覆盖，不得按 Config API/SDK 的参数名推断 ROS 属性层级，需要时用 `GetResourceType` 或官方资源文档确认后再写。

## 前提数据与输出

- 成员账号、文件夹等前提数据（账号 ID、文件夹 ID）来自资源目录侧，模板只引用其 ID，由调用方提供并按其要求控制可见性，不在知识库里固化具体账号。
- 输出属性只有 `AggregatorId`（账号组 ID），其他属性名都不能作为 `Fn::GetAtt` 目标。新建账号组后通常输出该 ID 供后续使用。最短局部片段（占位符，逻辑 ID 按实际模板替换）：

```json
{"Fn::GetAtt": ["<账号组逻辑ID>", "AggregatorId"]}
```

- `ALIYUN::Config::Rule` 没有接收账号组 ID 的属性，聚合关系在 Config 服务侧生效；资源独立性与显式顺序的处理见主入口。

## 未确认字段查证

`AggregatorAccounts` 列表项结构、`RD` 的完整语义、`FOLDER` 的完整条件句在离线摘录中截断。写值前先用 `aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "ALIYUN::Config::Aggregator"})` 查询官方 schema，再对照上方官方资源定义；仍无法确认就标记未核实，不写入模板。临时错误的等待、单次重试与停止条件按[创建与调整合规审计规则](knowledge://clouds/aliyun/products/config/rule-audit.md)的字段查证流程执行。
