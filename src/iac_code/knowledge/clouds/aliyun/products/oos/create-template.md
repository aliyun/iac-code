# 在 ROS 栈中创建 OOS 运维模板

返回[OOS 产品入口](knowledge://clouds/aliyun/products/oos/oos.md)。本专题对应 `ALIYUN::OOS::Template`；只读复用已有模板见[查询并复用已有 OOS 模板](knowledge://clouds/aliyun/products/oos/query-template.md)。

## 何时采用

- 需要把运维模板作为栈的一部分交付，随栈统一创建、更新、删除，并通过返回值把模板 ID 交给其他资源或栈输出。
- 模板已在云端存在、由其他方式维护、本栈只需读取时，改用数据源查询，避免同名冲突与重复管理。
- 云端已有同名模板、现在想改为随本栈统一维护时，先按下方「把云端已有模板迁入栈管理」核对归属，不要直接把同名忽略开关当作接管手段。

## 依赖与输入

调用方提供模板名称与符合 OOS 语法的正文（String 参数或字面量），正文语法见 [OOS 产品文档](https://help.aliyun.com/zh/oos/)。以下属性均位于 `Properties` 下，约束依据[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-oos-template)：

- `Content`（string，必填，允许更新）：OOS 模板正文，必须是 JSON 或 YAML 格式文本，最大 64 KB（schema 长度上限 65536）。在 ROS JSON 模板中作为字符串提供，可 `Ref` 引用 String 参数，注意字符串转义。
- `TemplateName`（string，必填，不允许更新）：最多 200 字符，仅限字母、数字、短横线（-）、下划线（_），不能以 `ALIYUN`、`ACS`、`ALIBABA`、`ALICLOUD` 开头。名称同时是数据源的查询键，命名要在创建前定好。
- `ResourceGroupId`（string，可选，允许更新）：资源组 ID，仅在有明确资源组归属需求时写入。
- `Tags`（map，可选，允许更新）：标签键值映射（完整路径 `Properties.Tags`），最多 20 个键值对，是 map 而非键值对象列表；仅在有明确分组、计费或检索需求时写入。

输入参数只写调用方明确要求的字段：`Content`、`TemplateName` 各用一个 String 参数经 `Ref` 引用即可承载；参数定义中的取值限制、`NoEcho` 等字段仅在调用方明确要求时写入。调用方指定参数名时显式绑定优先、仅其余输入按约定默认命名，必填以无 `Default` 表达，输出只取本资源官方返回值；绑定与核对清单见[查询专题的「输入绑定与输出引用边界」](knowledge://clouds/aliyun/products/oos/query-template.md)。`Description` 等参数元数据不是 `ALIYUN::OOS::Template` 的属性（官方属性表中没有该字段），未被明确要求时不要自行添加，否则会引入约定之外的输入字段，使交付物偏离调用方约定。

最短局部片段（仅示意 `Properties`）：

```json
"Properties": {
  "Content": {"Ref": "TemplateContent"},
  "TemplateName": {"Ref": "TemplateName"}
}
```

## 操作决策

- **同名模板冲突（`IgnoreExisting`，可选布尔，不允许更新）**：`False` 时 ROS 执行唯一性检查，存在同名模板则创建报错；`True` 时不检查唯一性，存在同名模板则跳过创建。预期同名模板可能已存在、且确认由外部维护而本栈只需跳过创建时用 `True`（跳过不等于接管）；要求同名冲突显式报错、或希望模板真正随栈维护时用 `False`。`True` 对栈更新与删除阶段的影响见下节「把云端已有模板迁入栈管理」。官方定义未给出默认值，需要确定默认行为时按[核对 OOS 资源的官方 schema](knowledge://clouds/aliyun/products/oos/schema-verification.md)查 `GetResourceType`，不要凭印象填写。若目的只是复用已有模板，优先用数据源，而不是靠 `IgnoreExisting` 跳过创建。
- **更新与改名**：`Content`、`Tags`、`ResourceGroupId` 允许更新；`TemplateName`、`IgnoreExisting` 不允许更新，改名需替换资源而非原地更新。名称需长期稳定时，先确认命名再创建。
- **返回值**（`Fn::GetAtt` 合法属性）：`TemplateId`（所创建模板的 ID，常用于栈输出及与数据源查询结果核对）、`TemplateName`（供同栈数据源引用，同时形成创建先后依赖）、`ExecutionPolicy`（执行策略）。返回值的具体类型与嵌套结构以官方 schema 为准。

## 把云端已有模板迁入栈管理

适用于控制台、API 或其他工具已创建同名模板，现在希望它随本栈统一维护的场景。`IgnoreExisting: True` 只是跳过创建，**不等于接管**：按[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-oos-template)，非 ROS 创建的模板在栈更新与删除阶段也会被忽略。对外部创建的同名模板，实际效果是：

- 栈更新时修改 `Content`（以及 `Tags`、`ResourceGroupId`）不会写回该模板，云端仍是旧正文；栈更新可能显示成功，实则形成栈声明与云端实际的配置漂移。
- 删除栈不会清理该模板，它继续留在云端由原维护方管理，原有引用方不受本栈生命周期影响。

迁移前按顺序核对：

1. **先查归属**：用 `DATASOURCE::OOS::Template` 按同名查询，取 `CreatedBy`、`TemplateId`（必要时 `UpdatedBy`、`UpdatedDate`）。栈内已有对应创建资源时，比对两侧 `TemplateId` 是否一致；否则结合 `CreatedBy` 与栈资源记录判断模板是否由本栈/ROS 创建。`CreatedBy` 的取值含义以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-oos-template)为准，不能仅凭名称相同或字符串猜测认定归属；查询与刷新写法见[查询并复用已有 OOS 模板](knowledge://clouds/aliyun/products/oos/query-template.md)。确认由本栈创建的，模板已在栈管理之下，直接随栈更新维护 `Content`，无需迁移。
2. **只需复用**：保留数据源引用正文与元数据即可，不要再放一个同名创建资源靠 `True` 跳过创建，那不会带来任何管理能力。
3. **确需随栈管理**：`IgnoreExisting` 取 `False`，让同名冲突在创建时显式报错而不是静默跳过；再处置既有模板——先用数据源取回 `Content` 与元数据留档，确认没有运维任务或执行仍在依赖它，并与归属方确认处置方式后再清理，不要未经确认删除外部模板；或改用新名称由本栈新建（名称是数据源查询键，且不允许更新）。清理后重建得到的是新模板而非接管原模板，需用数据源重新核对 `TemplateId` 并同步调用方引用。
4. **接管路径待官方确认**：把已存在资源纳入栈管理（如资源导入）的能力与前置条件，现有离线证据未核实，标注「待官方确认」；按[核对 OOS 资源的官方 schema](knowledge://clouds/aliyun/products/oos/schema-verification.md)与 [ROS 官方文档](https://help.aliyun.com/zh/ros/)查证后再采用，不得据此断言可部署。
5. **开关不能原地切换**：`IgnoreExisting` 与 `TemplateName` 都不允许更新，栈更新中无法把 `True` 改成 `False`，也无法改名；要改变取值只能替换资源（新建资源或新栈），替换前先按第 1 步确认归属与删除影响。
6. **写回验证**：迁移或更新后用数据源读回 `Content`、`Hash` 与栈内写入值比对（栈更新时需要重新查询的刷新设置见查询专题）；不一致即说明该模板仍未被本栈管理。

官方定义仅明确「非 ROS 创建」情形的忽略语义；同名模板由其他 ROS 栈创建时，更新与删除阶段如何处理，官方摘录未明确，需按官方定义核实后再决定是否沿用同一名称。

## 易错边界

- `Content` 的 JSON/YAML 要求指 OOS 正文本身的格式，与外层 ROS 模板的格式是两回事；OOS 正文的内部结构属于 OOS 自身语法，不要展开为 ROS 属性层级。
- `ExecutionPolicy` 只出现在返回值列表，官方属性表没有同名输入属性；不得凭返回值反推 `Properties` 字段，需要时查 `GetResourceType`。
- 创建报错常见原因：名称已被占用且未启用 `IgnoreExisting`；名称超长、含允许集合之外的字符或使用保留前缀；正文超过 64 KB 或不是 JSON/YAML 文本。
- 把 `IgnoreExisting: True` 当成迁移完成：它只跳过创建，外部模板的正文不会随栈更新写回，删栈也不清理，栈成功不代表云端配置已受控；判定与步骤见上方「把云端已有模板迁入栈管理」。
- 创建后供同栈数据源查询时，先创建后查询的依赖写法、条件一致与一致性核对，以及两类资源返回值集与 `Content`/`Tags` 输入输出方向的差异，见[查询并复用已有 OOS 模板](knowledge://clouds/aliyun/products/oos/query-template.md)。
