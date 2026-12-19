# 创建与复用 DataHub 项目和主题

返回主入口：[阿里云流数据处理平台 DataHub](knowledge://clouds/aliyun/products/datahub/datahub.md)。命名、必填与可用输出等约束见主入口“会改变设计的关键约束”，本页只记录操作决策，不重复字段定义。

## 何时采用

- 新建一套流式数据接入：在同一模板中先创建 `ALIYUN::DATAHUB::Project`，再在其下创建 `ALIYUN::DATAHUB::Topic`。
- 已有项目（由其他栈或手工创建）继续接入新主题：只声明 Topic，所属项目名由参数或字面量传入，模板中无需声明 Project 资源。“Topic 必须归属于某个 Project”是产品约束，“必须同模板创建 Project”不是。
- 只需要项目容器、暂不建主题：单独创建 Project 即可，它是可独立创建的顶层资源。
- 业务还要求实时统计/告警或落地到 MaxCompute、OSS：先按[拆分 DataHub 接入、计算与分发环节](knowledge://clouds/aliyun/products/datahub/plan-stream-delivery.md)拆分消费与分发环节，再决定本模板声明哪些资源；只创建项目与主题不构成端到端交付。加工结果还需被持续订阅或二次处理时，按[为流计算结果规划 DataHub 订阅主题](knowledge://clouds/aliyun/products/datahub/plan-result-topic.md)把承接结果的主题一并纳入模板范围。

字段约束以 [Project 官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-project#concept-2478123)与 [Topic 官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)为准；未覆盖字段按主入口的查询入口核实。

## 地域与可用性前提

- Topic 只能在官方支持的地域创建。[Topic 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)当前列出的常见地域为中国（杭州）、中国（上海）、中国（北京）、中国（张家口）、中国（深圳）、新加坡、马来西亚（吉隆坡）、德国（法兰克福）；这是摘录给出的常见示例，不是永久完整清单，实际可选地域以该资源定义与控制台为准。
- 目标地域不在支持范围时，先确认产品在该地域的可用性或改用地域，再排查属性取值：这类失败与命名、描述、记录类型约束无关，改属性取值不能绕过。
- Project 的可用地域按其[自身资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-project#concept-2478123)核对（排查顺序见[排查 DataHub 项目创建失败](knowledge://clouds/aliyun/products/datahub/troubleshoot-project-creation.md)）。同栈创建 Project 与 Topic 时两者都需在目标地域可用，不要把一方的地域清单当作另一方的已核实清单。
- 复用已有项目时，先确认目标项目所在地域与本次栈的地域一致；跨地域复用项目是否可行未被现有资料覆盖，需要时按主入口的查询入口核实，不据项目名推断地域。

## 复用已有项目还是同栈创建

- **复用已有项目**：Topic 的 `Properties.ProjectName` 直接引用 String 参数（`{"Ref": "<参数名>"}`）或传符合约束的名称字面量。填的是项目名称值，不是资源逻辑 ID；取值必须与目标项目的 `ProjectName` 一致，拼写或参数默认值漂移会导致创建失败或挂错项目。复用前先确认目标项目名本身满足命名约束。
- **同栈创建**：Topic 的 `ProjectName` 用 `Fn::GetAtt` 引用 Project 的输出属性，引用即建立隐式依赖，ROS 先创建被引用资源，无需再写 `DependsOn`。最短局部片段（占位符非实际取值，非完整模板）：

```json
"ProjectName": {"Fn::GetAtt": ["<资源逻辑ID>", "ProjectName"]}
```

- 无属性引用但仍需保证创建顺序时，在 Topic 资源上显式声明 `"DependsOn": "<资源逻辑ID>"`。
- Project 的名称与描述均不允许更新（约束见主入口）：创建或复用前按定值确认；后续需要不同取值时评估新建项目等替代方案，不能依赖栈更新修改。

## 传参与取值决策

- 名称参数可用 `MinLength`/`MaxLength`/`AllowedPattern` 与主入口的字符级命名约束对齐（`ProjectName` 为 3–32 个字符，模式须表达小写英文字母开头），把不合规名称挡在参数校验层；属性最终取值仍须满足资源 schema。
- 描述参数分资源处理：Project 的 `Comment` 是 3~1024 个**字节**的字节口径，字符级 `MinLength`/`MaxLength` 只能前置收敛，不能替代对最终描述的字节核算，判定方法与反例见[排查 DataHub 项目创建失败](knowledge://clouds/aliyun/products/datahub/troubleshoot-project-creation.md)；Topic 的 `Comment` 官方资源定义正文为 3~1024 个**字符**（字符口径，见 [Topic 官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)），`GetResourceType` 摘要未列该区间属摘要不全。两者计数单位不同，不得互相套用。
- 必填的落实方式是“不提供 `Default`”：创建栈时未给参数传值且模板未定义默认值，ROS 会报错（[ROS 参数说明](https://help.aliyun.com/zh/ros/user-guide/parameters)）。`Required` 虽是合法参数字段，但只影响控制台前端是否显示为必填，不参与参数校验；写 `Required: true` 不能让参数在校验层面变成必填，也不能替代“无默认值”。交付要求限定参数字段集合时，不补写未要求的字段。
- 逐资源核对输入绑定：Project 的必填输入只有 `ProjectName`、`Comment`，Topic 另有 `TopicName`、`RecordType`，两套集合不得互套。每个属性的引用来源必须是为该属性业务值声明的输入，不要误用另一资源或另一用途的输入；控制资源是否创建的开关值属于 `Condition`，不填入业务属性。`RecordType` 的传参与取值限制见[选择 DataHub 记录类型与存储配置](knowledge://clouds/aliyun/products/datahub/select-record-type.md)。
- 必填/可选集合以 ROS 资源定义为唯一权威：主入口所列 Topic 必填/可选划分已按[Topic 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)正文与 `GetResourceType` 摘要双源核对一致，重抓同一官方页不构成新核对。DataHub OpenAPI/SDK 接口的参数必填性是另一套契约，可能与 ROS 不同；凭 API/SDK 记忆觉得“某属性好像必填/可选”不构成对已核实 ROS 集合的存疑，不触发保险性联网复核。只有官方来源冲突、版本差异或新增未覆盖字段才按主入口查询入口核实。
- `AssociationProperty` 须使用已确认取值（高频参考表见 [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)）。DataHub 名称/描述类自由文本参数在已确认表中无对应项，不得臆造取值：交付要求未指定关联属性元数据时直接省略该字段，不必为此读取参数规范页或联网查表；交付要求指定时再查表核对，无已确认取值且检索无法确认时省略该字段并在交付说明中如实注明。其他参数元数据（如 `Description`）只在交付要求或已核实规范明确要求且取值可核实时添加，交付要求限定字段集合时以该要求为准，不为通用建议补写未要求的字段。
- 每个资源显式写出 `Properties`；可选属性（`Lifecycle`、`ShardCount`）的启用决策见记录类型专题。

## 输出与条件引用

- `Ref` 可引用已声明资源、已声明参数或支持的 ROS 伪参数；`Fn::GetAtt` 只能获取已声明资源的合法输出属性，不能把参数或伪参数当作被取属性的资源。两者合法目标集合不同，不得混用。跨资源取属性优先使用主入口已列出的 `Fn::GetAtt` 可用输出。
- 共享规范默认要求输出定义 `Label`（应用访问链接用 `Console.` 前缀，见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)）；但交付要求限定输出字段集合或要求保留原有输出字段时，`Label`、`Description` 等输出内字段一并受该限定约束，以交付要求为准，不为通用规范补写未要求的字段。
- 取主题名称用 `Fn::GetAtt` 的 `TopicName`（官方返回值描述为“Topic 名称”），不要用输入参数的值替代资源返回属性，也不要把 `Ref` 当作已核实的名称来源。`Fn::GetAtt` 的第一个元素必须是本模板中实际声明、承担创建的那个 `ALIYUN::DATAHUB::Topic` 资源的逻辑 ID：栈负责新建/配置主题时，输出从该创建资源读取，不能指向只读查询资源、其他资源，也不要把属性值或资源类型名当作逻辑 ID。创建类与只读查询类资源各自支持的返回属性不一定相同，不得相互套用；`ALIYUN::DATAHUB::Topic` 是创建类类型，其输出以主入口列出的集合为准，只读查询类类型的返回字段未被现有资料覆盖，需要时按主入口的查询入口核实。
- 返回集合之外的属性不是合法取属性目标：Project 只返回 `ProjectName`，从 Project 取不到 `TopicName`，不得跨资源取属性；Topic 的 `Comment`、`RecordType`、`RecordSchema`、`ShardCount`、`Lifecycle` 不在返回集合内，需要这些取值时引用为该属性声明的输入，不要写成 `Fn::GetAtt`。
- 资源与输出可挂 `Condition` 实现按条件创建；资源受 `Condition` 控制且输出引用该资源时，输出须声明相同 `Condition`，避免引用未创建的资源。条件函数（`Fn::Equals` 等）用法见 ros-template.md。

## 易错边界

- Topic 的 `ProjectName` 与实际项目名不一致，或不满足项目命名约束，创建会失败；这是复用已有项目时最常见的错误。
- 同栈创建时既无属性引用也无 `DependsOn`，Topic 可能先于 Project 创建而失败。
- 只按字符数检查 Project 的 `Comment`，会漏掉过短描述和多字节内容超限，见[排查 DataHub 项目创建失败](knowledge://clouds/aliyun/products/datahub/troubleshoot-project-creation.md)。
- 模板结构正确与离线校验通过不等同于云端部署验证；库存、权限、部署与运行时健康须另行确认，不据此宣称云端创建结果。
