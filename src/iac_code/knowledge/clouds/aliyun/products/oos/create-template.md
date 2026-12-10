# 在 ROS 栈中创建 OOS 运维模板

返回[OOS 产品入口](knowledge://clouds/aliyun/products/oos/oos.md)。本专题对应 `ALIYUN::OOS::Template`；只读复用已有模板见[查询并复用已有 OOS 模板](knowledge://clouds/aliyun/products/oos/query-template.md)。

## 何时采用

- 需要把运维模板作为栈的一部分交付，随栈统一创建、更新、删除，并通过返回值把模板 ID 交给其他资源或栈输出。
- 模板已在云端存在、由其他方式维护、本栈只需读取时，改用数据源查询，避免同名冲突与重复管理。

## 依赖与输入

调用方提供模板名称与符合 OOS 语法的正文（String 参数或字面量），正文语法见 [OOS 产品文档](https://help.aliyun.com/zh/oos/)。以下属性均位于 `Properties` 下，约束依据[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-oos-template)：

- `Content`（string，必填，允许更新）：OOS 模板正文，必须是 JSON 或 YAML 格式文本，最大 64 KB（schema 长度上限 65536）。在 ROS JSON 模板中作为字符串提供，可 `Ref` 引用 String 参数，注意字符串转义。
- `TemplateName`（string，必填，不允许更新）：最多 200 字符，仅限字母、数字、短横线（-）、下划线（_），不能以 `ALIYUN`、`ACS`、`ALIBABA`、`ALICLOUD` 开头。名称同时是数据源的查询键，命名要在创建前定好。
- `ResourceGroupId`（string，可选，允许更新）：资源组 ID，仅在有明确资源组归属需求时写入。
- `Tags`（map，可选，允许更新）：标签键值映射（完整路径 `Properties.Tags`），最多 20 个键值对，是 map 而非键值对象列表；仅在有明确分组、计费或检索需求时写入。

最短局部片段（仅示意 `Properties`）：

```json
"Properties": {
  "Content": {"Ref": "TemplateContent"},
  "TemplateName": {"Ref": "TemplateName"}
}
```

## 操作决策

- **同名模板冲突（`IgnoreExisting`，可选布尔，不允许更新）**：`False` 时 ROS 执行唯一性检查，存在同名模板则创建报错；`True` 时不检查唯一性，存在同名模板则跳过创建，且非 ROS 创建的模板在栈更新或删除阶段也会被忽略。预期同名模板可能已存在且不应由本栈管理时用 `True`；要求同名冲突显式报错时用 `False`。官方定义未给出默认值，需要确定默认行为时按[核对 OOS 资源的官方 schema](knowledge://clouds/aliyun/products/oos/schema-verification.md)查 `GetResourceType`，不要凭印象填写。若目的只是复用已有模板，优先用数据源，而不是靠 `IgnoreExisting` 跳过创建。
- **更新与改名**：`Content`、`Tags`、`ResourceGroupId` 允许更新；`TemplateName`、`IgnoreExisting` 不允许更新，改名需替换资源而非原地更新。名称需长期稳定时，先确认命名再创建。
- **返回值**（`Fn::GetAtt` 合法属性）：`TemplateId`（所创建模板的 ID，常用于栈输出及与数据源查询结果核对）、`TemplateName`（供同栈数据源引用，同时形成创建先后依赖）、`ExecutionPolicy`（执行策略）。返回值的具体类型与嵌套结构以官方 schema 为准。

## 易错边界

- `Content` 的 JSON/YAML 要求指 OOS 正文本身的格式，与外层 ROS 模板的格式是两回事；OOS 正文的内部结构属于 OOS 自身语法，不要展开为 ROS 属性层级。
- `ExecutionPolicy` 只出现在返回值列表，官方属性表没有同名输入属性；不得凭返回值反推 `Properties` 字段，需要时查 `GetResourceType`。
- 创建报错常见原因：名称已被占用且未启用 `IgnoreExisting`；名称超长、含允许集合之外的字符或使用保留前缀；正文超过 64 KB 或不是 JSON/YAML 文本。
- 创建后供同栈数据源查询时，先创建后查询的依赖写法、条件一致与一致性核对，以及两类资源返回值集与 `Content`/`Tags` 输入输出方向的差异，见[查询并复用已有 OOS 模板](knowledge://clouds/aliyun/products/oos/query-template.md)。
