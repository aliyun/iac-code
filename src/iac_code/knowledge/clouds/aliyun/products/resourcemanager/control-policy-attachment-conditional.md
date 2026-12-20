# 按条件绑定管控策略的配置排查

产品入口与核心选型见[阿里云资源管理（Resource Management）](knowledge://clouds/aliyun/products/resourcemanager/resourcemanager.md)「核心选型」；策略创建、复用与输出见[创建自定义管控策略](knowledge://clouds/aliyun/products/resourcemanager/create-control-policy.md)，策略条件创建与被跳过策略的引用处置见[按条件创建管控策略](knowledge://clouds/aliyun/products/resourcemanager/control-policy-conditional.md)。栈外既有策略纳管迁移中的绑定与下游标识保护见[既有管控策略纳入模板的归属与保护](knowledge://clouds/aliyun/products/resourcemanager/migrate-existing-control-policy.md)。本页只处理 `ALIYUN::ResourceManager::ControlPolicyAttachment` 的常见绑定故障与配置排查：目标与策略配对、预期跳过与漏绑错绑分流、不可更新字段处置；不改变既有策略创建、资源目录、委派管理员、角色与资源组专题结论。

## 何时采用

- 官方定义说明该类型用于绑定自定义管控策略：需要把已核实的自定义管控策略绑定到 Root 节点、资源夹或成员账号时声明本资源；仅创建或复用策略不等于绑定。
- **创建不等于绑定**：`ALIYUN::ResourceManager::ControlPolicy` 只创建策略，`AttachmentCount` 仅是「被引用的次数」返回值，不能证明绑定完成；绑定须由本资源或栈外治理操作完成，并以栈事件与云端查询核验。
- 同一模板只在治理环境绑定时，绑定资源与其输出按条件启用；调用方未要求条件时不声明 `Conditions`。绑定可与同栈创建的策略组合，也可只绑定调用方传入的既有策略。
- 目标与策略均已由调用方或云端证据核实后才提交绑定；模板能引用标识不证明目标存在、策略存在或云端已绑定。
- 依赖核对：Root 节点、资源夹与成员账号是资源目录的组织对象，目录开通输出的语义见[按条件开通资源目录](knowledge://clouds/aliyun/products/resourcemanager/resource-directory-conditional.md)；`TargetId` 与 `PolicyId` 的存在性由调用方或云端查询核实。官方摘录未给出本资源与其他类型的固有栈依赖，组合部署按各自定义核对，不臆造依赖。

## 绑定决策与条件核对

1. **按调用方意图核对启用环境**：沿用[按条件创建管控策略](knowledge://clouds/aliyun/products/resourcemanager/control-policy-conditional.md)「条件链与预期跳过判定」逐环节核对——调用方实际环境取值 → `Fn::Equals` 比较字面量（若参数已声明 `AllowedValues`，须在其中且拼写、大小写一致；未声明时不把样例取值当完整枚举）→ 绑定资源所挂 `Condition` 名与 `Conditions` 声明逐字一致 → 字面量须对应调用方要求绑定的环境。资源与输出各挂不同条件时，先按启用语义判定哪方挂错并修正；绑定条件挂错会把绑定挪到错误环境，造成漏绑或错绑。
2. **分流预期跳过与配置错误**：
   - 条件成立且正是调用方指定的治理环境：进入目标与策略配对；绑定成功与否仍以栈事件和云端查询为准。
   - 条件不成立且调用方本就要求该环境不绑定：预期跳过，按「输入参数与输出核对」处置被跳过绑定的引用。
   - 条件不成立但调用方要求该环境绑定：先判条件链；比较字面量、条件名、启用语义或输出条件任一不符，属配置错误，修正条件或引用，不把漏绑包装成预期跳过。
   - 绑定挂到另一语义的条件（例如挂在表示「不执行该操作」的取值上）：属启用环境颠倒，按调用方意图修正资源与输出条件，不为消错删条件、另造同语义条件或强行绑定。
   - 任一环节不一致，或必填缺失、目标类别与标识来源不合规、业务属性误用环境/开关输入，均属配置错误，先修配置。
3. **目标与策略配对**：条件应成立的环境里，两项标识必须同时可解析且已核实——
   - `TargetId`：官方定义给出取值为 Root ID、资源夹 ID、成员账号 UID。先记录目标类别与标识来源，再核对传入值确实属于该类别且目标实际存在；同栈 `ALIYUN::ResourceManager::ResourceDirectory` 输出中的 `ResourceDirectoryId`、`RootFolderId` 与 `MasterAccountId` 各有语义；拟作 `TargetId` 前先核实其确为官方定义的目标标识，不得互替。类别错配，或挪用环境开关、策略名、角色 `RoleId`/`Arn`、资源组 ID 或其他资源输入充当目标，会造成错绑。
   - `PolicyId`：指向已核实的自定义管控策略。同栈创建时，策略资源须在与绑定相同的启用环境创建，绑定经 `{"Fn::GetAtt": ["<策略逻辑ID>", "PolicyId"]}` 取其输出；策略在该环境被跳过而绑定仍需执行时，改为调用方经专用输入参数传入已核实的既有 `PolicyId`，处置细则见[按条件创建管控策略](knowledge://clouds/aliyun/products/resourcemanager/control-policy-conditional.md)「下游引用处置」。`ControlPolicyName`、`PolicyType`、`AttachmentCount` 都不是策略 ID。
   - 两个字段均必填；目标或策略任一配错都属配置错误，即使字段类型与条件语法均合法。环境/开关参数只供 `Conditions` 比较，不得 `Ref` 进 `TargetId` 或 `PolicyId` 充当标识。

## 不可更新字段与变更处置

- `TargetId` 与 `PolicyId` 官方均标注「允许更新：否」。变更绑定目标或策略时，不得承诺原地生效；实际更新行为（替换为新绑定、更新被拒绝或其他机制）先经[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-resourcemanager-controlpolicyattachment)或 ROS `GetResourceType` 核实，未说明时标「未核实」并保守处置。
- 变更前清点云端既有绑定与下游引用，避免新旧绑定并存造成重复管控或漏绑；变更结果以栈事件与云端查询为准，不以模板字段修改推定云端已换绑。

## 输入参数与输出核对

- `PolicyId`、`TargetId` 官方类型均为 String，对应输入也用 `String`，不因其他资源存在对象或列表属性而照搬 `Json`。每个属性接自己的专用输入；先核对是否把环境/开关、策略名、目标类别标识、角色或资源组标识误接到本资源属性，再核对下游引用。参数命名与元数据按调用方点名核对，不把产品属性必填外推成通用模板规则。
- 出现输入参数问题时，逐个资源核对调用方的明确绑定、其余参数命名规则和下游引用，先定位误用的输入再修正；出现类型或输出错误时，核对创建资源与只读数据源各自支持的返回属性，不互用。
- `Fn::GetAtt` 第二元素合法取值：`PolicyType`、`Description`、`AttachDate`、`PolicyName`、`TargetId`、`PolicyId`。输出经 `Fn::GetAtt` 读实际返回属性，不直接引用资源自身；需要策略标识用 `PolicyId`，需要绑定目标用 `TargetId`。`AttachDate` 是绑定时间，可作为绑定环节的核对线索；`PolicyType`、`PolicyName`、`Description` 是策略元数据，都不能替代标识。
- 被跳过的绑定资源，其 `Ref`/`Fn::GetAtt` 引用（覆盖其他资源 Properties 与全部 Outputs）按[按条件创建管控策略](knowledge://clouds/aliyun/products/resourcemanager/control-policy-conditional.md)「下游引用处置」逐项处置：只在绑定环境有意义的输出随资源同条件跳过，或改为调用方提供且已核实的既有来源，并记录理由；不留无条件 `Fn::GetAtt`。绑定被跳过的环境不产生云端绑定，不能以策略已创建或字段齐备推定已绑定。

## 排查结论须记录

① 绑定条件链核对结果（环境取值、比较字面量、条件名、预期启用环境与所挂条件是否一致）；② 目标类别与标识来源（Root ID、资源夹 ID 或成员账号 UID，是否已核实存在）；③ 策略来源（同栈创建输出或调用方传入的已核实 `PolicyId`）；④ 绑定被跳过时的引用处置与相关输出条件；⑤ 不可更新字段变更时的处置与「实际更新行为未核实」标注；⑥ 以栈事件与云端查询核验的绑定结果。云端绑定状态未核实时标「未核实」，并给出[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-resourcemanager-controlpolicyattachment)或[资源管理产品指南](https://help.aliyun.com/zh/resource-management/)查询入口。

## 易错边界

- 把策略已创建当成目标已绑定，或用 `AttachmentCount` 证明绑定。
- 绑定条件挂错环境：启用语义颠倒导致治理环境漏绑或非治理环境错绑；资源与输出条件分别核对。
- 环境/开关参数 `Ref` 进 `TargetId`/`PolicyId`；`TargetId` 误接策略输入、`PolicyId` 误接目标输入，或挪用其他资源标识配对。
- `TargetId` 类别与标识来源错配。
- 策略被跳过仍留无条件 `Fn::GetAtt` 引用其输出；输出失败不等于云端绑定成功，也不得用其他资源输出替代。
- 变更 `TargetId`/`PolicyId` 时承诺原地生效，未核实实际更新行为与云端换绑结果。
- 字段齐备只证明模板可离线核对；云端绑定与生效以栈事件和实际查询为准。

依据：[ALIYUN::ResourceManager::ControlPolicyAttachment 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-resourcemanager-controlpolicyattachment)（用途、`TargetId`/`PolicyId` 必填与不允许更新、目标取值、`Fn::GetAtt` 返回清单）；策略创建与 `AttachmentCount` 语义见[ALIYUN::ResourceManager::ControlPolicy 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-resourcemanager-controlpolicy)；条件链与引用处置沿用[按条件启用角色与资源组查询](knowledge://clouds/aliyun/products/resourcemanager/conditional-deployment.md)与[按条件创建管控策略](knowledge://clouds/aliyun/products/resourcemanager/control-policy-conditional.md)的已核实规则；条件语法见[ROS 条件（Conditions）官方文档](https://help.aliyun.com/zh/ros/user-guide/conditions)。
