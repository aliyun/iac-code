# MPS 转码作业提交、配置迁移与排查

返回[媒体处理 MPS 产品入口](knowledge://clouds/aliyun/products/mps/mps.md)。本页面向 `ALIYUN::MPS::TranscodeJob`，字段级 schema 以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mps-transcodejob)为准。

## 何时采用

- 已有或即将有可用管道、需要把输入 OSS 对象转码为一个或多个输出对象时，采用 `ALIYUN::MPS::TranscodeJob`；它只提交作业，不创建或调整管道。
- 必填 `Input`（输入配置）、`OutputBucket`（输出 Bucket 名）、`Outputs`（输出配置列表）、`PipelineId`（管道 ID）；`OutputLocation` 可选（输出 Bucket 地域），是否填写按资源定义与部署地域判断，不要为“字段完整”补齐。模板顶层 `Description`、`Metadata` 未被请求时不要添加（[ROS 模板结构](https://help.aliyun.com/zh/ros/user-guide/template-structure)）。模板需要作业 ID 时用 `{"Fn::GetAtt": ["<JobLogicalId>", "JobIds"]}`。
- 必填属性的外部输入绑定无 `Default` 的参数即为必填，未传值即报错；`Required` 仅影响控制台必填展示、不参与校验，不要为表达必填追加，其余约束与元数据字段只在被明确要求时写入（[Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。
- `Input` 与 `Outputs` 可直接写 JSON 对象/数组，也可整体经 `Ref` 引用 `Json` 参数；两种写法的嵌套字段与编码约束相同。内联展开时先核对字段名与层级，不要按 MPS API/SDK 参数名猜测 ROS 结构。
- 作业属性全部不可原地更新，改任何字段都按新建作业或替换资源处理，见下文“更新已管理作业”“更新前核对”。

## 输入决策

- `Input` 是配置对象，不是字符串 URL。必填子字段为 `Bucket`、`Location`、`Object`：`Bucket` 是输入文件所在 OSS Bucket，`Location` 是该 Bucket 所在数据中心（OSS Region），`Object` 是包含文件名在内的完整 OSS ObjectKey，并须按 UTF-8 做 URL Encoding；不要用 Bucket 名称拼接 URL 代替 ObjectKey（[参数详情](https://help.aliyun.com/zh/mps/developer-reference/parameter-details)）。
- 源文件为 ADPCM/PCM 时 `Audio` 与 `Container` 必填，其他格式按需。OSS Bucket 配置防盗链白名单时必须填写 `Referer`，未设置则不要为“完整”添加（[参数详情](https://help.aliyun.com/zh/mps/developer-reference/parameter-details)）。
- 输入 OSS Bucket 必须与当前 MPS 服务所在地域一致，由 `Input.Location` 如实表达；跨地域输入应改用同地域 Bucket 或调整服务地域。

## 输出与模板决策

- `Outputs` 是 Output 对象列表（JSON 数组），最多 30 项；不要写成单个对象。每个输出至少包含 `OutputObject`（含文件名和扩展名的完整输出路径）与 `TemplateId`；除 M3U8 文件外，输出文件名需要带扩展名。多路输出逐项核对子字段（[参数详情](https://help.aliyun.com/zh/mps/developer-reference/parameter-details)、[普通转码](https://help.aliyun.com/zh/mps/media-transcoding)）。
- `OutputBucket` 只写 Bucket 名称，输出地域由 `OutputLocation` 表达；输出 Bucket 必须与 MPS 服务同地域。跨地域需求应调整 Bucket/服务地域或输出目标，而不是把地域拼进 Bucket 名称或输出路径。
- 优先选用满足编码需求的系统预置模板，不满足再创建或引用自定义模板；引用前确认 `TemplateId` 在目标地域和账号下可用，避免提交失败（[普通转码](https://help.aliyun.com/zh/mps/media-transcoding)）。
- 输出路径与输入路径相同但文件不同名时不会覆盖源文件；同名是否覆盖由 OSS 配置决定，配置为禁止覆盖时同名输出写入失败。建议输出不与源文件同名，批量命名可用官方占位符，常见示例为 `{ObjectPrefix}`、`{FileName}`、`{ExtName}`，占位符路径同样按 URL Encoding 处理（[普通转码](https://help.aliyun.com/zh/mps/media-transcoding)、[参数详情](https://help.aliyun.com/zh/mps/developer-reference/parameter-details)）。

## 管道引用与结果输出

- 复用已有管道时 `PipelineId` 用调用方提供的真实管道 ID，通常经 `Ref` 引用 String 参数；同栈新建管道时用 `{"Fn::GetAtt": ["<管道资源逻辑 ID>", "PipelineId"]}`。第一个元素必须是模板中实际声明、调用方指定的管道逻辑 ID，不是类型短名 `Pipeline`；标识、状态与配额判断见[管道创建、复用与调度](knowledge://clouds/aliyun/products/mps/pipeline-setup.md)。
- `Properties.Outputs` 是作业输出配置列表，模板顶层 `Outputs` 是模板输出段；二者名称相同但层级与含义不同。

## 更新已管理作业：可改范围与保留规则

- 可改范围仅限本次请求：修改已管理作业的某项配置（输出对象、所属管道、输入绑定或创建条件等）时，只改调用方明确请求的字段，改某项输出只改对应 `Outputs` 项的子字段，其余项保持原值；`Input`、`OutputBucket`、`Outputs`、`PipelineId`、`OutputLocation` 中未被点名的部分必须与原模板逐项一致，含字面值、引用表达式与嵌套子字段，未声明的可选项保持不声明。未涉及的其他资源（尤其是管道资源）、参数（名称、类型、默认值、`AllowedValues`、`NoEcho` 等）、输出、条件、依赖与元数据一律不改、不删、不重排，不擅自重命名既有逻辑 ID、参数名或输出名；调用方本次明确指定的标识与绑定属于请求内容，需落实并同步下游引用。
- 全部属性不可更新意味着任何字段改动都走新建作业或替换资源：官方“允许更新”列对全部属性均为否；替换后作业获得新的 `JobIds`，旧作业 ID 不随替换延续。替换只是执行效果，不是重写模板的理由：仍以原模板为基线做最小差异，重新生成最小模板会丢掉既有输入、输出与管道绑定（[TranscodeJob schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mps-transcodejob)）。
- 改绑输入只换 `Ref` 目标：调用方声明由另一参数提供某属性（如 `Input`）时，把该属性直接改为 `{"Ref": "<调用方参数>"}`；同型参数取值形状相同，不要臆断它是含同名键的包裹对象而追加 `Fn::Select`/`Fn::Jq` 提取——`Fn::Select` 按键选取时键不存在且未设默认值会返回空字符串，绑定会静默失效（[Fn::Select](https://help.aliyun.com/zh/ros/user-guide/function-select)）；只有调用方明确说明参数是多字段容器并点名取值键时才提取。原参数声明即使不再被引用也保留，除非明确要求删除。逐资源核对明确绑定：作业输入参数只承载作业属性，不要误用管道 `Name` 参数或另一资源的输入；其余参数名以调用方明确给出的为准，未指定的沿用既有命名，并核对下游引用。
- 属性整体由 `Json` 参数经 `Ref` 承载时（如 `Input`、`Outputs`），改输入对象或某项输出是调用方参数取值层面的变更：保留该 `Ref` 绑定与参数声明，不要为改一项而把属性内联展开或重写其他 `Outputs` 项；改参数取值同样改变作业属性取值，仍按新建或替换评估（[Ref](https://help.aliyun.com/zh/ros/user-guide/ref)）。同一参数被多个资源或输出引用时先列出全部消费方，未在请求内的消费方保持原绑定与取值。
- 创建条件按请求改绑并复用既有条件：把作业资源 `Condition` 指向模板中语义匹配的既有条件名，不为同一判断新增重复条件或改动其他条件定义；引用该作业 `JobIds` 的模板输出必须与资源同条件，否则条件不成立时输出引用未创建的资源。
- 改作业所属管道不等于改管道：只调整作业 `PipelineId` 的引用——复用已有管道时换真实 ID 或其 String 参数，同栈管道用 `Fn::GetAtt` 指向实际声明的管道逻辑 ID；管道资源自身的属性不随作业更新而改动。确需同时更新管道时，按[管道增量更新与配置保留](knowledge://clouds/aliyun/products/mps/pipeline-update.md)另行最小差异处理。
- 补全未解析类型按栈职责选型：栈需新建并提交作业时用创建型 `ALIYUN::MPS::TranscodeJob`，官方返回属性为 `JobIds`，不能换成只读查询类资源；创建型与查询型支持的 `Fn::GetAtt` 属性不同，按各自资源定义核对，不要互相套用。

## 更新前核对：三份清单与更改集

- 变更字段清单：仅限本次请求涉及的属性或绑定，逐项记录旧值到新值。
- 保留字段清单：作业其余全部属性的原值与原表达式，以及未涉及的资源、参数、输出、条件；以原模板为基线逐段比对 `Parameters`、`Resources`、`Outputs`、`Conditions` 的键集合与取值，只允许变更清单内的差异；被改字段只允许请求内的最小表达式变化，新增函数或包裹结构按未请求变更回退。
- 受影响引用清单：作业 `JobIds` 输出的消费方（模板输出与外部系统持有的旧作业 ID，替换后产生新 ID、不自动迁移，需同步）；`PipelineId` 的引用方式（`Ref` String 参数还是 `Fn::GetAtt` 同栈管道，改绑后创建顺序与依赖是否仍正确，替换作业不得改变引用方式或顺手改动管道资源）；新输出与既有输出文件的路径冲突与覆盖风险（见“输出与模板决策”）。
- 预览用更改集而不是直接更新：`CreateChangeSet`（`ChangeSetType=UPDATE`）生成预览，`GetChangeSet` 读取 `Changes`，确认后 `ExecuteChangeSet` 才生效；`UpdateStack` 直接更新、无预览。预期仅目标作业 `Action=Modify` 且 `Replacement=True` 或等价的 `Remove` 加 `Add`，管道与其他资源无意外动作（[使用更改集更新资源栈](https://help.aliyun.com/zh/ros/user-guide/create-a-change-set)）。
- 更改集只列资源变更（`Change.Type` 为 `Resource`），参数、输出、条件的增删改不会出现在预览里，必须另按原模板逐项核对；`Action=Modify` 时用 `ResourceChange.PropertyChanges` 的 `Name`/`BeforeValue`/`AfterValue` 确认只有请求字段变化（[更改集数据结构](https://help.aliyun.com/zh/ros/user-guide/data-structures)）。
- 预览有不确定项时回到模板判断：目标值来自 `Ref`/`Fn::GetAtt` 时 `Evaluation=Dynamic`，`Replacement` 可能为 `Conditional`，不能当作“不会替换”；`AfterValue` 为 `<known_after_apply>` 或敏感值被隐去时按原模板与参数实际取值核对。出现意外动作先修正保留规则再重新预览，不要直接执行。
- 顺序：先保证可改范围与保留规则正确，再评估替换引发的重复转码成本与输出覆盖影响，成本可接受不等于可放宽保留规则。交付前确认暴露作业 ID 的输出仍用 `Fn::GetAtt` 读 `JobIds`，未被输入参数或其他值替代。

## 排查顺序

1. 先核对 `PipelineId` 是真实管道 ID 或同栈 `Fn::GetAtt` 引用，管道未暂停且配额未耗尽。
2. 再核对输入：`Bucket`、`Location`、`Object` 层级正确且输入 OSS 与 MPS 服务同地域，`Object` 已 URL 编码，ADPCM/PCM 的 `Audio`/`Container` 与防盗链 `Referer` 条件已满足。
3. 然后核对输出：Bucket 同地域、`Outputs` 不超过 30 项，输出路径、扩展名、`TemplateId` 与同名覆盖策略符合预期。
4. 最后按 `JobIds` 查询作业状态或消费 MNS 通知；错误指向地域、权限、模板或配额时回到对应前提修正，不要盲目重复提交。

## 官方资料

- [`ALIYUN::MPS::TranscodeJob` 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mps-transcodejob)
- [MPS 参数详情](https://help.aliyun.com/zh/mps/developer-reference/parameter-details)
- [MPS 普通转码](https://help.aliyun.com/zh/mps/media-transcoding)
- [ROS 更改集数据结构](https://help.aliyun.com/zh/ros/user-guide/data-structures)
- [使用更改集更新资源栈](https://help.aliyun.com/zh/ros/user-guide/create-a-change-set)
