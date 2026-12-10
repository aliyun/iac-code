# 变量组管理与流水线关联

返回产品入口：[云效 DevOps（DEVOPS）](knowledge://clouds/aliyun/products/devops/devops.md)。

## 何时采用

- 多条流水线需要复用同一组变量，或希望变量集中维护、统一变更时：用 `ALIYUN::DEVOPS::VariableGroup` 创建变量组，再用 `ALIYUN::DEVOPS::PipelineRelations` 声明式关联到目标流水线，替代在云效控制台逐条手工绑定；不要试图修改 `Pipeline` 的属性或在流水线 YAML 中臆造 ROS 引用。
- 变量只服务单条流水线时，可直接写在流水线定义内；其 YAML 语法属云效侧，须查云效官方文档。
- 变量组只承载变量，不自动对任何流水线生效；目标流水线与变量组均已存在时只声明 `PipelineRelations`，需要同栈新建时组合 `VariableGroup`、`Pipeline` 与本资源（见下文取舍）。

## VariableGroup：配置判断

- 必填 `Name`、`OrganizationId`、`Variables`（list），均位于 `Properties` 下。`Variables` 可整体经 `Ref` 引用 `Json` 类型参数由调用方提供，最终解析值须为 JSON 数组。
- 官方文档给出的 `Variables` 列表项字段：`isEncrypted`（Boolean，是否加密）、`name`（String，变量名称）、`value`（String，变量值），均必填。常见示例：`[{"isEncrypted": true, "name": "name1", "value": "value1"}]`；完整定义以[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-devops-variablegroup)为准，不得把常见示例当作完整校验白名单。
- 可选 `Description`（变量组描述），仅在要求时写入。
- 输出 `VariableGroupId`：`{"Fn::GetAtt": ["<变量组逻辑ID>", "VariableGroupId"]}`；`Ref` 返回值语义未核实，需要时先查官方 schema。
- 敏感值处理分两层：变量级加密用列表项 `isEncrypted`；要求模板参数取值不回显时，在承载 `Variables` 的参数定义内写 `"NoEcho": true`。`NoEcho` 是 `Parameters` 下对应参数定义内的参数级元数据，不写在资源 `Properties` 下，未要求时不主动添加，确切行为以官方 ROS 模板参数语法为准（见 [模板参数专题](knowledge://clouds/aliyun/products/ros/template-parameters.md)）。

## PipelineRelations：配置判断

- 只表达关联关系，不创建流水线或变量组本身：`PipelineId` 与 `RelObjectIds` 指向的对象须已存在，或由同一模板中其他已声明资源经引用先行创建。
- 四个必填属性（官方文档未列出可选属性），均位于 `Properties` 下：
  - `OrganizationId`（string）：目标流水线所属企业。
  - `PipelineId`（number）：不要写成字符串；经 `Number` 参数传入时最终须解析为数字。可从流水线链接（如 `https://flow.aliyun.com/pipelines/【PipelineId】/current`）获取；同栈创建流水线时可用 `{"Fn::GetAtt": ["<流水线逻辑ID>", "PipelineId"]}` 取值，形成隐式创建依赖。
  - `RelObjectIds`（list）：当前仅支持变量组 ID。可整体经 `Ref` 引用 `Json` 参数，最终解析值须为 JSON 数组；写成列表字面量并以内嵌函数取值的写法未核实，使用前先查官方 ROS 模板语法与该资源 schema，未确认时由调用方在 `Json` 参数值中提供已有变量组 ID。元素类型与结构细节以官方 schema 为准，不得凭 API/SDK 参数推断。
  - `RelObjectType`（string）：官方文档记载当前仅支持 `VARIABLE_GROUP`（关联变量组），未列出其他可用取值。取值须与 `RelObjectIds` 中的 ID 类型对应，由调用方提供，不在模板内写死或补默认值。完整取值范围以[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-devops-pipelinerelations)为准，属版本敏感的当前记载，不推广为产品永久限制；未经核实的取值不得使用，也不得凭 API/SDK 参数推断其他关联类型可用。
- 输出：官方可用 `Fn::GetAtt` 输出属性为空，不得臆造可导出属性或从其他资源借用属性名。`Ref` 指向该已声明资源本身是合法的 ROS 引用，但返回值语义未核实；需要导出其标识时先查官方 schema 确认表达式。
- `DependsOn` 只声明创建顺序，不会自动填充 ID。
- 要求被关联资源 ID 取值不回显时，在承载 `RelObjectIds` 的 `Json` 参数定义内写 `"NoEcho": true`（参数级元数据，规则同 `Variables`）。
- 关联建立后流水线如何消费变量组属云效侧行为（流水线 YAML 内部语法），未核实，使用前查云效官方文档（入口：[云效帮助中心](https://help.aliyun.com/zh/yunxiao/)）。

## 复用已有与同栈创建怎么选

- 复用已有：调用方经 `Number` 参数提供流水线 ID、经 `Json` 参数提供变量组 ID 列表，模板只声明 `PipelineRelations`。适合流水线与变量组已在云效侧维护、只需补关联的场景。
- 同栈新建：流水线 ID 经 `{"Fn::GetAtt": ["<流水线逻辑ID>", "PipelineId"]}` 注入（隐式依赖）；把新建 `VariableGroup` 的 `VariableGroupId` 经函数组合进 `RelObjectIds` 列表项的写法未核实，使用前先查官方 ROS 模板语法与该资源 schema，未确认时由调用方提供已有变量组 ID。
- 三类资源共用同一企业 ID 参数（含义见产品入口）。按条件选择性建立关联是 ROS 通用能力：资源条目与其输出挂同一 `Condition`，通用写法见 [ROS 模板专题](knowledge://clouds/aliyun/products/ros/ros-template.md)。

## 易错边界

- `PipelineId` 写成字符串，或 `RelObjectIds` 最终解析结果不是 JSON 数组。
- 对 `PipelineRelations` 使用未经核实的 `Fn::GetAtt` 属性名。
- 把“当前仅支持 `VARIABLE_GROUP`”推广为产品永久限制，或使用未核实的枚举值。
- 把 `NoEcho` 写进资源 `Properties`，或在未要求时主动添加。
- 凭 API/SDK 参数推断 `RelObjectIds` 列表项结构，或把 `Variables` 常见示例当作完整校验白名单。
- 离线校验只覆盖模板结构，不证明云端关联结果或变量组内容正确。
