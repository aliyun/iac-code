# 查询并复用已有 OOS 模板

返回[OOS 产品入口](knowledge://clouds/aliyun/products/oos/oos.md)。本专题对应 `DATASOURCE::OOS::Template`；新建模板见[在 ROS 栈中创建 OOS 运维模板](knowledge://clouds/aliyun/products/oos/create-template.md)。

## 何时采用

- OOS 模板已由控制台、其他栈或调用方创建，本栈只需读取其正文或元数据，或把正文、格式、标签等传给其他资源与栈输出。
- 只读数据源，不创建、不修改、不删除模板，不能用于管理模板生命周期；需要随栈管理时改用创建资源。

## 依赖与输入

以下属性均位于 `Properties` 下，约束依据[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-oos-template)：

- `TemplateName`（string，必填，允许更新）：查询键，可为字面量、`Ref` 引用参数，或 `Fn::GetAtt` 引用同栈创建资源的 `TemplateName` 输出。官方定义只列出这一个查询键，未提供按 `TemplateId` 查询的输入；需要其他查询方式先核对官方 schema，不要推断输入属性。
- 查询目标必须在查询时已存在于云端；名称是否存在、权限是否足够无法离线确认。
- `TemplateVersion`（string，可选，允许更新）：格式为 `"v"+数字`，取值范围 v1–v200，不能写裸数字或其他前缀；不填默认查询最新版本。需要结果可复现时固定历史版本，跟随最新内容时省略。

## 操作决策

- **栈更新时的刷新策略（`RefreshOptions`，string，可选，允许更新）**：`Never`（默认值）在更新栈时不刷新数据源、保留原查询结果；`Always` 在更新栈时重新查询。模板可能在栈外被修改、需要每次更新取最新内容时用 `Always`；追求稳定引用时保留默认。
- **返回值**（`Fn::GetAtt` 合法属性，按用途取用）：
  - 标识与正文：`TemplateId`、`Content`（模板正文）、`Hash`（模板内容的 SHA256，可用于内容一致性比对）、`TemplateFormat`（模板格式，官方示例取值 JSON/YAML）。
  - 类型与共享：`TemplateType`（官方示例取值 Automation/State/Package）、`ShareType`（官方示例取值 Public/Private）、`HasTrigger`（是否含有触发器）、`Description`（模板描述）。
  - 归属与审计：`ResourceGroupId`、`Tags`（标签键值，官方描述为 1–20 个键值对）、`CreatedBy`、`UpdatedBy`、`CreatedDate`、`UpdatedDate`。
  - 上述示例取值不是完整枚举，取值定义与嵌套结构（如 `Tags`）以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-oos-template)为准。

## 同栈先创建后查询

同一 ROS 模板中先创建 OOS 模板、再由数据源按名称查询引用时，必须保证模板资源创建完成后再查询：

- **隐式依赖（推荐）**：数据源的 `TemplateName` 通过 `Fn::GetAtt` 取创建资源的 `TemplateName` 返回值，如 `"TemplateName": {"Fn::GetAtt": ["OosTemplate", "TemplateName"]}`，既保证名称一致，又自动形成创建先后依赖，无需重复 `DependsOn`。
- **显式依赖**：`TemplateName` 通过 `Ref` 引用参数或取字面量、未引用创建资源时，必须在数据源资源上写 `DependsOn` 指向模板资源。
- **条件一致**：创建资源受 `Condition` 控制而可能不创建时，引用它的数据源与相关 `Outputs` 应使用一致的条件，避免查询不存在的模板；条件为假时资源不创建、输出不产生。条件用 `Fn::Equals` 等函数比较参数取值与指定值，通用语法见 [ROS Conditions 官方文档](https://help.aliyun.com/zh/ros/user-guide/conditions)。
- **一致性核对点**（创建成功后）：数据源输出的 `TemplateId`、`Content` 应与创建资源输出的 `TemplateId` 及写入的 `Content` 一致，也可比对 `Hash`；名称一致性对照创建资源的 `TemplateName` 输出核对。这是创建成功后的验收标准，不代表云端结果已验证。

## 易错边界

- 返回值列表不含 `TemplateName`：它只是输入属性，对数据源用 `Fn::GetAtt` 取 `TemplateName` 是非法引用；需要输出名称时引用相应参数，或使用创建资源的 `TemplateName` 返回值。
- 两类资源的返回值集不同：`TemplateName`、`ExecutionPolicy` 仅在创建资源的返回值列表中；`Content`、`TemplateFormat`、`TemplateType`、`Hash` 等仅在数据源的返回值列表中；`TemplateId` 两者均有。对创建资源取 `Content` 同样非法。
- `Content`、`Tags` 方向相反：在创建资源上是 `Properties` 输入，在数据源上是输出属性，层级与方向不同。
- 以为数据源会自动跟随外部更新：默认 `Never`，栈更新时不重新查询；需要最新内容要显式写 `RefreshOptions: Always`。
