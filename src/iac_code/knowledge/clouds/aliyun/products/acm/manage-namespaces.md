# 创建与复用 ACM 命名空间

查询侧判断见[查询 ACM 命名空间清单](knowledge://clouds/aliyun/products/acm/query-namespaces.md)。

## 先决定创建还是复用

创建 `ALIYUN::ACM::Namespace` 会在账号里新增一个真实的隔离单元，先判断是否真的需要：

- 生产、测试等不同环境需要各自独立的配置集合时，为每个环境创建一个命名空间；同一环境内共享配置的多个应用不必按应用拆分。
- 应用只是要接入已存在的命名空间：复用其 `NamespaceId`，把 ID 或接入点作为参数由调用方传入，不再声明创建资源。重复创建只会新增隔离边界，不会覆盖或合并已有配置。
- 不确定是否已存在：先用数据源盘点清单再决定，见查询专题。
- 需要判断某个名称是否已被占用：数据源只能取全量清单，不能当作存在性检查接口；只能在模板之外比对清单，或改由调用方确认。
- 默认命名空间由账号自带，不要用创建资源去「补」默认命名空间。

## 名称与必填输入

`Properties.Name` 是唯一必填属性，类型 String，取值属业务输入：可写字面量，或用 `Ref` 引用已声明的 String 参数由调用方给值；必填参数不设 `Default`，也不要在模板里固化业务名或示例取值。参数按共享规范定义中英文 `Label`（见 [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)）。

```json
"Properties": {"Name": {"Ref": "<已声明的 String 参数>"}}
```

[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-acm-namespace#concept-2473472)的属性表把 `Name` 的约束列标为「无」，并标注允许更新：

- 文档未给出长度、字符集或唯一性规则，不要凭记忆写入这类限制；确有校验需求时查 ROS `GetResourceType` 或 ACM 产品文档。
- 「允许更新」只说明属性可更新，官方文档未说明更新名称时是原地修改还是替换资源；涉及既有配置的延续性时先核实再设计变更。
- 共享参数规范要求为参数添加 `AssociationProperty`，但离线材料没有已核实的 ACM 命名空间名称关联属性取值：需要时先检索 ROS 官方文档或 schema 确认后再写；无法确认时如实说明，不得臆造取值。

## 输出与下游引用

创建成功后可用 `Fn::GetAtt` 取两个已核实属性（同上官方资源文档）：

- `NamespaceId`：命名空间 ID，供后续资源、输出或调用方引用，也是与数据源清单比对的键。
- `Endpoint`：命名空间接入点，供应用侧连接该命名空间读写配置。

```json
{"Fn::GetAtt": ["<命名空间资源逻辑 ID>", "NamespaceId"]}
```

该资源 `Ref` 的返回值语义未核实，输出优先用 `Fn::GetAtt`；输出属性的资源归属见入口「关键约束」。

## 同栈先建后查：顺序与条件

- 同一模板先创建命名空间、再查询清单时，为数据源显式声明对创建资源的 `DependsOn`（ROS 通用能力，见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)），否则查询可能先于创建执行。局部片段（逻辑 ID 为占位符，实际以任务指定名称为准）：

```json
"<数据源逻辑 ID>": {
  "Type": "DATASOURCE::ACM::Namespaces",
  "DependsOn": "<命名空间资源逻辑 ID>",
  "Properties": {}
}
```

- `DependsOn` 只保证执行顺序，不保证查询结果立刻包含刚创建的命名空间；实际返回内容取决于云端执行。对一致性敏感的流程，不要以查询结果作为创建成功的判据，创建结果用创建资源的 `NamespaceId` 输出。
- 按环境条件部署时，在 `Conditions` 中用 `Fn::Equals` 比较环境参数与目标环境值（ROS 通用能力）：受条件控制的资源与引用它的输出使用同一 `Condition`；创建资源与等待它的数据源使用相容条件，避免「创建被跳过而查询仍按依赖执行」的组合。

## 易错边界与未核实项

- 创建资源只负责命名空间本身，不发布配置，也不保证应用侧连接可用。
- 未核实项：`Ref` 返回值、`Name` 的命名约束、可用的 `AssociationProperty` 取值，以及摘要未列出的其他 Properties 与输出属性。按入口的查证顺序先取 schema，无法确认时在交付说明中写明，不要凭记忆填写。
- 本页结论只覆盖 `ALIYUN::ACM::Namespace`；其他 ACM 资源类型的必填项与条件必选项按各自资源定义核对。

## 官方来源

- `ALIYUN::ACM::Namespace` 资源定义、属性约束与输出：https://help.aliyun.com/zh/ros/developer-reference/aliyun-acm-namespace#concept-2473472
