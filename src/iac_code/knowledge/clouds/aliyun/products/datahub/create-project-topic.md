# 创建与复用 DataHub 项目和主题

返回主入口：[阿里云流数据处理平台 DataHub](knowledge://clouds/aliyun/products/datahub/datahub.md)。命名、必填与可用输出等约束见主入口“会改变设计的关键约束”，本页只记录操作决策，不重复字段定义。

## 何时采用

- 新建一套流式数据接入：在同一模板中先创建 `ALIYUN::DATAHUB::Project`，再在其下创建 `ALIYUN::DATAHUB::Topic`。
- 已有项目（由其他栈或手工创建）继续接入新主题：只声明 Topic，所属项目名由参数或字面量传入，模板中无需声明 Project 资源。“Topic 必须归属于某个 Project”是产品约束，“必须同模板创建 Project”不是。
- 只需要项目容器、暂不建主题：单独创建 Project 即可，它是可独立创建的顶层资源。

字段约束以 [Project 官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-project#concept-2478123)与 [Topic 官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)为准；未覆盖字段按主入口的查询入口核实。

## 复用已有项目还是同栈创建

- **复用已有项目**：Topic 的 `Properties.ProjectName` 直接引用 String 参数（`{"Ref": "<参数名>"}`）或传符合约束的名称字面量。填的是项目名称值，不是资源逻辑 ID；取值必须与目标项目的 `ProjectName` 一致，拼写或参数默认值漂移会导致创建失败或挂错项目。复用前先确认目标项目名本身满足命名约束。
- **同栈创建**：Topic 的 `ProjectName` 用 `Fn::GetAtt` 引用 Project 的输出属性，引用即建立隐式依赖，ROS 先创建被引用资源，无需再写 `DependsOn`。最短局部片段（占位符非实际取值，非完整模板）：

```json
"ProjectName": {"Fn::GetAtt": ["<资源逻辑ID>", "ProjectName"]}
```

- 无属性引用但仍需保证创建顺序时，在 Topic 资源上显式声明 `"DependsOn": "<资源逻辑ID>"`。
- Project 的名称与描述均不允许更新（约束见主入口）：创建或复用前按定值确认；后续需要不同取值时评估新建项目等替代方案，不能依赖栈更新修改。

## 传参与取值决策

- 名称参数可用 `MinLength`/`MaxLength`/`AllowedPattern` 与主入口的字符级命名约束对齐（`ProjectName` 为 3–32 个字符的字符口径，模式须表达小写英文字母开头），把不合规名称挡在参数校验层；属性最终取值仍须满足资源 schema。
- 描述参数分资源处理：Project 的 `Comment` 官方为 3~1024 个字节的字节口径，字符级 `MinLength`/`MaxLength` 只能做前置收敛，不能替代对最终描述的字节核算，判定方法与反例见[排查 DataHub 项目创建失败](knowledge://clouds/aliyun/products/datahub/troubleshoot-project-creation.md)；Topic 的 `Comment` 官方摘要未给出长度约束，需要时查官方定义确认，不得套用 Project 的区间。
- `AssociationProperty` 须使用已确认取值（高频参考表见 [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)）。DataHub 名称/描述类自由文本参数在已确认表中无对应项，不得臆造取值；无已确认取值且检索无法确认时，省略该字段并在交付说明中如实注明。其他参数元数据（如 `Description`）只在交付要求或已核实规范明确要求且取值可核实时添加，交付要求限定字段集合时以该要求为准，不为通用建议补写未要求的字段。
- 每个资源显式写出 `Properties`；可选属性（`Lifecycle`、`ShardCount`）的启用决策见[选择 DataHub 记录类型与存储配置](knowledge://clouds/aliyun/products/datahub/select-record-type.md)。

## 输出与条件引用

- `Ref` 可引用已声明资源、已声明参数或支持的 ROS 伪参数；`Fn::GetAtt` 只能获取已声明资源的合法输出属性，不能把参数或伪参数当作被取属性的资源。两者合法目标集合不同，不得混用。跨资源取属性优先使用主入口已列出的 `Fn::GetAtt` 可用输出。
- 共享规范默认要求输出定义 `Label`（应用访问链接用 `Console.` 前缀，见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)）；但交付要求限定输出字段集合或要求保留原有输出字段时，`Label`、`Description` 等输出内字段一并受该限定约束，以交付要求为准，不为通用规范补写未要求的字段。
- 资源与输出可挂 `Condition` 实现按条件创建；资源受 `Condition` 控制且输出引用该资源时，输出须声明相同 `Condition`，避免引用未创建的资源。条件函数（`Fn::Equals` 等）用法见 ros-template.md。

## 易错边界

- Topic 的 `ProjectName` 与实际项目名不一致，或不满足项目命名约束，创建会失败；这是复用已有项目时最常见的错误。
- 同栈创建时既无属性引用也无 `DependsOn`，Topic 可能先于 Project 创建而失败。
- 只按字符数检查 Project 的 `Comment`，会漏掉过短描述和多字节内容超限，见[排查 DataHub 项目创建失败](knowledge://clouds/aliyun/products/datahub/troubleshoot-project-creation.md)。
- 模板结构正确与离线校验通过不等同于云端部署验证；库存、权限、部署与运行时健康须另行确认，不据此宣称云端创建结果。
