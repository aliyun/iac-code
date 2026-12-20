# 既有管控策略纳入模板的归属与保护

产品入口见[阿里云资源管理（Resource Management）](knowledge://clouds/aliyun/products/resourcemanager/resourcemanager.md)「核心选型」。本页处理栈外已生效、可能已绑定的自定义管控策略（`ALIYUN::ResourceManager::ControlPolicy`）纳入 ROS 模板治理时的归属判断、接管证据与保护顺序；新建属性、参数与输出见[创建自定义管控策略](knowledge://clouds/aliyun/products/resourcemanager/create-control-policy.md)，条件创建与被跳过策略的引用处置见[按条件创建管控策略](knowledge://clouds/aliyun/products/resourcemanager/control-policy-conditional.md)，绑定配对与换绑保护见[按条件绑定管控策略的配置排查](knowledge://clouds/aliyun/products/resourcemanager/control-policy-attachment-conditional.md)。

## 何时采用：先分复用、纳入与变更

- **继续复用既有标识**：下游只需引用该策略或其 `PolicyId`，生命周期仍由栈外治理。不声明 `ALIYUN::ResourceManager::ControlPolicy`，由调用方经专用输入参数传入已核实的既有 `PolicyId`；引用不改变维护归属，也不产生栈生命周期管理。若同时确需由栈管理绑定，另声明 `ALIYUN::ResourceManager::ControlPolicyAttachment` 并把同一既有 `PolicyId` 接其专用输入，策略本身仍不声明；目标配对与换绑保护见[按条件绑定管控策略的配置排查](knowledge://clouds/aliyun/products/resourcemanager/control-policy-attachment-conditional.md)。不为取得 ID 或「便于管理」新建同名重复策略。
- **确需栈管生命周期才规划纳入**：需要由栈统一创建、更新和处置策略配置，且维护归属已交接时，才进入纳入路径；先完成下文核对清单与纳管路径核实。导入/纳管机制未获官方证实时不宣称接管，按保护性新建与切换迁移。
- **只是改配置走变更分流**：先确认改的对象是栈内策略还是栈外既有策略，再按字段可更新性处理，不借变更之名行纳管之实。

## 核实顺序与查询入口

按「云端既有事实 → 模板字段能力 → 实际执行结果」取证，前一步未闭合不进入下一步：

1. **云端既有事实**：按既有 `PolicyId`（必填请求参数）调用 [GetControlPolicy](https://help.aliyun.com/zh/resource-management/resource-directory/developer-reference/api-resourcemanager-2020-03-31-getcontrolpolicy) 取回 `PolicyName`、`PolicyDocument`、`Description`、`EffectScope`、`PolicyType`、`AttachmentCount` 现值作为比对基线；该接口不返回绑定目标明细。绑定现状另按同一 `PolicyId`（必填）调用 [ListTargetAttachmentsForControlPolicy](https://help.aliyun.com/zh/resource-management/resource-directory/developer-reference/api-resourcemanager-2020-03-31-listtargetattachmentsforcontrolpolicy) 取回绑定节点的 `TargetId`、`TargetType`、`TargetName`、`AttachDate`，按分页取全量并核对 `TotalCount`，再与绑定栈事件互证。
2. **模板字段能力**：必填性、可更新性与 `Fn::GetAtt` 返回清单查[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-resourcemanager-controlpolicy)或 ROS `GetResourceType`；查询接口的返回字段不能反推 ROS 属性、导入语义或纳管机制。
3. **实际执行结果**：新建、更新、绑定与退役以栈事件和云端复查为准，模板字段齐备不推定云端结果。

查询失败先核对 `PolicyId` 是否为云端实际标识、调用身份是否具备资源管理读取权限，再重试一次；仍无结果就标「未核实」并停在复用分支，不重复同一失败查询，也不用名称或引用次数替代云端事实。

## 迁移前核对清单

逐项记录取值、来源与核实状态；缺证据标「未核实」，未闭合前不改模板、不删除既有策略。

1. **策略标识与类型**：记录云端实际 `PolicyId`，唯一定位既有策略；`ControlPolicyName` 只是名称，同名不证明同一策略实例。同时记录 `PolicyType`（查询接口官方示例为 `Custom`）：本类型创建的是自定义管控策略，既有策略非自定义时能否由本类型管理摘录未覆盖，标「未核实」，不纳入。
2. **内容与描述**：记录既有 `PolicyDocument`、`Description` 现值，作为与模板目标值逐项比对的基线；字段约束见[创建自定义管控策略](knowledge://clouds/aliyun/products/resourcemanager/create-control-policy.md)。
3. **生效范围**：记录既有 `EffectScope` 实际取值；ROS 资源定义给出 `RAM`，表示仅对 RAM 用户或 RAM 角色生效。查询返回值与 ROS 支持的取值不一致时，不得按原地更新处理，标「未核实」并按下文变更分流先查官方定义或 ROS `GetResourceType`。
4. **维护归属**：确认创建与维护方（控制台、其他栈、脚本或治理平台）、是否已被其他栈声明管理、变更与退役责任人、交接是否完成，避免双栈争管。
5. **绑定现状**：逐项记录目标类别、`TargetId`、绑定来源（`ALIYUN::ResourceManager::ControlPolicyAttachment` 或栈外治理操作）与核实状态，以绑定目标查询（入口见「核实顺序与查询入口」）和绑定栈事件为证。`AttachmentCount` 仅是「被引用的次数」，不给出绑定目标明细，也不能证明绑定或接管成立。
6. **下游引用**：盘点本模板 Outputs 与其他资源 Properties、其他栈、绑定资源及外部系统固化的旧 `PolicyId`，逐项记录引用属性、位置、条件状态与切换后的验证方式。
7. **窗口与回退**：迁移窗口内冻结既有策略内容、生效范围、绑定与栈外变更；确认失败时退回「继续复用既有标识」，不把删栈当回退。

## 接管证据与同名边界

- 官方资源定义说明该类型用于创建自定义管控策略；摘录未提供把栈外既有策略导入或纳管为栈资源的机制，也没有可传入既有 `PolicyId` 的导入属性。声明本资源默认是新建一条策略，不是接管。
- 判定接管成立需三项同时具备：官方定义或 schema 明确该类型的导入/纳管语义；栈事件显示既有策略被更新而非新建；云端返回的 `PolicyId` 与既有标识一致。缺任一项按「未核实」处理。
- 同名声明结果（接管、冲突失败或创建出同名新策略）摘录未说明，标「未核实」；改模板前先查[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-resourcemanager-controlpolicy)或 ROS `GetResourceType`，无结论时保持复用或栈外管理。
- 删旧腾名高风险：删除既有策略可能使旧 `PolicyId` 的绑定与下游引用失效；删除对既有绑定、管控效果、恢复与名称复用的影响摘录未覆盖，未经核实不得采用。

## 按字段可更新性分流变更

- `ControlPolicyName`、`PolicyDocument`、`Description` 官方标注允许更新：仅对已确认归属的栈内策略走栈更新路径；内容变更可能改变已绑定目标的管控效果，变更前清点绑定目标与业务影响，变更后以栈事件与云端查询核验。
- `EffectScope` 官方标注不允许更新且取值 `RAM`：不得当作原地调整；实际更新行为（替换重建、更新被拒绝或其他机制）未核实，先经官方定义或 ROS `GetResourceType` 核实，并核对 `PolicyId` 等输出与下游引用后再提交。
- 换目标或换策略属于绑定关系变更，不是本资源字段更新；`TargetId` 与 `PolicyId` 在绑定资源上均不允许更新，按[按条件绑定管控策略的配置排查](knowledge://clouds/aliyun/products/resourcemanager/control-policy-attachment-conditional.md)「不可更新字段与变更处置」核对。

## 绑定与下游标识保护顺序

确需纳入而接管路径未获证实时，按新建与切换保护既有策略，顺序不可颠倒：

1. **盘点并冻结**：完成核对清单，锁定旧 `PolicyId`、内容、生效范围、绑定现状与全部下游引用，冻结栈外变更。
2. **新建策略**：按[创建自定义管控策略](knowledge://clouds/aliyun/products/resourcemanager/create-control-policy.md)声明资源，名称、内容、生效范围、描述与既有策略逐项核对；旧策略退役前避开既有名称，不依赖未核实的同名接管。
3. **绑定另核**：新策略创建成功不继承旧策略的绑定；绑定须经 `ALIYUN::ResourceManager::ControlPolicyAttachment` 或栈外治理操作建立。目标与策略配对、条件启用与换绑行为按[按条件绑定管控策略的配置排查](knowledge://clouds/aliyun/products/resourcemanager/control-policy-attachment-conditional.md)核实，避免新旧绑定并存造成重复管控或漏绑。
4. **逐项切换并验证**：把确需栈管的下游引用从旧 `PolicyId` 逐项改为新策略输出 `{"Fn::GetAtt": ["<策略逻辑ID>", "PolicyId"]}`，覆盖模板 Outputs、其他资源属性、其他栈、绑定资源与固化旧标识的外部系统；每项切换后以栈事件与云端查询验证绑定与管控效果。条件分支中的引用处置见[按条件创建管控策略](knowledge://clouds/aliyun/products/resourcemanager/control-policy-conditional.md)「下游引用处置」。
5. **旧策略退役**：全部引用与绑定切换并验证通过后，重扫确认无残留依赖，再按企业栈外治理流程退役旧策略。删除 ROS 资源或删栈是否解绑、是否删除产品侧策略摘录未覆盖，不臆造 `Import` 或删除类字段；旧 `PolicyId` 退役后可复用性未核实。

## 禁止动作

- 把同名声明、模板字段齐备或 `AttachmentCount` 当成接管或绑定证明。
- 归属或纳管路径未核实就声明纳管、删除既有策略或删旧腾名。
- 把 `EffectScope` 调整当原地更新，或未核实换绑行为就改 `TargetId`/`PolicyId`。
- 复用分支只传 `PolicyId` 就宣称内容、绑定与管控效果已核实；用名称、被引用次数、角色 `RoleId`/`Arn`、资源组 ID 或 `TargetId` 充当 `PolicyId`。
- 迁移期间让栈与栈外流程同时改同一策略；换绑后不清理旧绑定；为消错删条件、强行创建或挪用另一资源的输入/输出。

## 迁移方案应明确

核对清单逐项结果与核实状态；复用/纳入/变更的选择条件与理由；接管证据或「未核实」标注与查询入口；绑定与下游标识保护项、逐项切换与验证结论；禁止动作规避说明。云端存在性、内容、绑定状态与部署结果未核实时标「未核实」，不以模板字段齐备推定云端结果。

依据：[ALIYUN::ResourceManager::ControlPolicy 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-resourcemanager-controlpolicy)（创建语义、字段更新标记、`EffectScope` 取值 `RAM`、`PolicyId`/`AttachmentCount` 返回清单）；[ALIYUN::ResourceManager::ControlPolicyAttachment 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-resourcemanager-controlpolicyattachment)（绑定语义、`TargetId`/`PolicyId` 必填且不允许更新、目标取值）。既有策略现值核实见[GetControlPolicy](https://help.aliyun.com/zh/resource-management/resource-directory/developer-reference/api-resourcemanager-2020-03-31-getcontrolpolicy)（`PolicyId` 必填，返回策略内容、生效范围、类型与被引用次数）；绑定目标清单见[ListTargetAttachmentsForControlPolicy](https://help.aliyun.com/zh/resource-management/resource-directory/developer-reference/api-resourcemanager-2020-03-31-listtargetattachmentsforcontrolpolicy)（`PolicyId` 必填，分页返回 `TargetId`/`TargetType`/`AttachDate` 等）。导入/纳管、同名冲突、删除与删栈影响摘录未覆盖，查询入口为上述定义、ROS `GetResourceType` 与[资源管理产品指南](https://help.aliyun.com/zh/resource-management/)。
