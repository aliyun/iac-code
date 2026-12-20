# 创建自定义管控策略

产品入口与核心选型见[阿里云资源管理（Resource Management）](knowledge://clouds/aliyun/products/resourcemanager/resourcemanager.md)；调用方要求按环境条件启用时，条件创建、预期跳过与配置错误分流见[按条件创建管控策略](knowledge://clouds/aliyun/products/resourcemanager/control-policy-conditional.md)；栈外存量策略只引用还是纳入栈管理的归属分流与保护顺序见[既有管控策略纳入模板的归属与保护](knowledge://clouds/aliyun/products/resourcemanager/migrate-existing-control-policy.md)。

## 何时采用：新建、复用还是纳入既有策略

- 栈内新建自定义管控策略并随栈管理生命周期：声明 `ALIYUN::ResourceManager::ControlPolicy`。官方定义说明该类型用于创建自定义管控策略，必填 `ControlPolicyName`、`PolicyDocument`、`EffectScope`。
- 只需引用既有策略，且该策略由栈外治理流程维护：不声明本资源，由调用方经专用输入参数传入已核实的既有 `PolicyId`，引用处用 `{"Ref": "<参数名>"}`；不为取得 ID 强行创建重复策略。
- 栈外已生效、可能已绑定的既有策略要改由模板治理：先判维护归属，再选继续复用、纳入或按字段可更新性变更；同名声明不等于接管，引用也不改变维护归属。核对清单、接管证据与保护顺序见[既有管控策略纳入模板的归属与保护](knowledge://clouds/aliyun/products/resourcemanager/migrate-existing-control-policy.md)。
- 与 `ALIYUN::ResourceManager::Role`、`DATASOURCE::ResourceManager::ResourceGroup` 无固有属性依赖，可独立或组合声明。`EffectScope` 表示管控策略对 RAM 用户或 RAM 角色生效的作用范围，不因此产生模板内引用关系：`RoleId`/`Arn` 是角色标识，资源组 ID 与组元数据属于资源组，都不是策略标识。
- 官方资源定义未给出把策略绑定或挂载到目标对象的属性；本资源只负责创建策略，`AttachmentCount` 仅是「被引用的次数」返回值，不能证明绑定完成。绑定、解绑等治理操作另查[资源管理产品指南](https://help.aliyun.com/zh/resource-management/)，不在模板中臆造属性或机制。

## 依赖与配置判断

属性位于 `Resources.<逻辑ID>.Properties` 顶层，共四项：

- `ControlPolicyName`（String，必填，允许更新）：策略名称，长度 1–128 个字符，必须以英文字母开头，可包含英文字母、数字和短划线（`-`）。
- `PolicyDocument`（String，必填，允许更新）：管控策略内容，最大 2048 个字符；策略语言与示例按资源定义页所链官方资料核对，不在本页转述。
- `EffectScope`（String，必填，不允许更新）：生效范围，官方定义给出取值 `RAM`，表示管控策略仅针对 RAM 用户或 RAM 角色生效。「允许更新」为否：改生效范围不能当作原地调整；直接改模板前先经官方定义或 ROS `GetResourceType` 核实实际更新行为（替换重建还是更新被拒绝），未说明时标注「未核实」，并核对 `PolicyId` 等输出与下游引用。
- `Description`（String，可选，允许更新）：描述，长度 1–1024 个字符，必须以英文字母开头，可包含英文字母、数字、下划线（`_`）和短划线（`-`）。

参数取舍：只写必填与调用方明确要求的属性、参数、输出、条件与依赖；「无默认值的必填参数」用不设 `Default` 表达，不自动加 `Required` 等元数据，写法见[ROS 模板结构（Parameters）官方文档](https://help.aliyun.com/zh/ros/user-guide/overview-10)。`AllowedValues`、`MinLength`、`MaxLength`、`Pattern`、`Label`、参数定义 `Description`、`AssociationProperty` 等参数级约束与元数据字段只在调用方明确指定时写入；官方定义给出 `EffectScope` 取值 `RAM` 与名称/描述长度和字符规则，是属性值核对依据，不自动搬成参数约束。

**参数类型按本类型资源定义核对，不照搬角色页约定**：`ControlPolicyName`、`PolicyDocument`、`EffectScope`、`Description` 官方类型均为 String，对应参数用 `String`。`PolicyDocument` 是策略内容字符串，不是 ROS `Json` 属性；`EffectScope` 是字符串取值 `RAM`，也不是 `Json`。`NoEcho` 仅在调用方要求用于敏感值时写入，不因属性名或内容形态自动添加。每个属性绑定自己的专用输入，不误用角色扮演策略、资源组 ID 等其他资源的输入。

## 调用方绑定与输出

- 调用方点名的资源逻辑 ID、参数名、输出名与引用表达式逐字保留；未单独指定参数名时，常见约定是资源逻辑 ID 拼接属性原名（如 `<逻辑ID>EffectScope`）。资源键、派生参数名前缀、`Fn::GetAtt` 第一元素与条件所挂资源使用同一逻辑 ID，改名时同步全部引用。
- 排查只改已定位的错误字段；调用方要求保留的逻辑 ID、参数名、输出名、条件定义与未被引用参数不因消错删除，修正后按本页约束回读。
- 逐项核对每个属性接自己的专用输入；环境/开关参数只供 `Conditions` 比较，不得 `Ref` 进策略属性充当内容。出现输入参数问题时，逐个资源核对调用方明确绑定、其余参数命名规则和下游引用，检查是否误用另一资源的输入。
- `Fn::GetAtt` 第二元素合法取值：`PolicyType`、`Description`、`AttachmentCount`、`PolicyDocument`、`ControlPolicyName`、`EffectScope`、`PolicyId`。策略标识用 `PolicyId`，如 `{"Fn::GetAtt": ["<策略逻辑ID>", "PolicyId"]}`；`PolicyType` 是策略类型，`AttachmentCount` 是被引用次数，都不是标识。官方摘录未给出 `Ref` 对该资源的返回语义，需要标识时用上述输出，不直接引用资源自身，也不假定 `Ref` 语义。

## 易错边界

- 把 `EffectScope` 或 `PolicyDocument` 参数写成 `Json` 并自动加 `NoEcho`：两者在本类型均为 String；参数类型与敏感标记逐项按资源定义和调用方要求核对。
- 把官方属性取值自动转成参数 `AllowedValues`：`EffectScope` 的 `RAM` 用于核对属性值；`AllowedValues` 只在调用方明确指定取值限制时写入，否则保持参数定义最小。
- 用 `AttachmentCount`、`PolicyType` 当策略标识：标识是 `PolicyId`。
- 把不可更新的 `EffectScope` 当作原地调整，未核实实际更新行为与下游影响就提交。
- 复用分支只传 `PolicyId` 就宣称策略内容、绑定与效果已核实：这些须调用方或云端证据。
- 字段齐备只证明模板可离线核对；策略实际创建、内容合法性与云端生效以栈事件与返回为准。

依据：[ALIYUN::ResourceManager::ControlPolicy 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-resourcemanager-controlpolicy)的属性表、属性约束与 `Fn::GetAtt` 返回清单。摘录未覆盖的绑定或挂载机制、不可更新属性的实际更新行为，查该定义或[资源管理产品指南](https://help.aliyun.com/zh/resource-management/)。
