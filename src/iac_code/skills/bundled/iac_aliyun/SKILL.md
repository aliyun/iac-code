---
name: iac-aliyun
description: 阿里云 Alibaba Cloud ROS/Terraform IaC 模板生成、解释、完善、校验、询价与部署
when_to_use: 当用户请求阿里云/Alibaba Cloud/Alicloud 的 ROS 模板、资源栈、Terraform alicloud provider 模板生成、解释、完善、校验、询价、部署、更新或删除时，必须先调用 skill 工具加载 iac-aliyun。
user_invocable: false
auto_trigger:
  script: auto_trigger.py
---

# 阿里云 IaC 技能

阿里云 IaC 模板生成、解释、完善与部署。帮助用户通过 ROS/Terraform 模板管理云资源。

## 地域

所有 API 调用都需要地域，按以下优先级确定：
1. **用户指定**（如"在北京创建"）→ 使用用户指定的地域
2. **工具默认地域**（用户未指定时）→ aliyun_api 工具的 region_id 参数描述中会显示默认地域（如 `Defaults to 'cn-hangzhou'`），使用该默认值并告知用户
3. **均无**（工具参数无默认值且用户未指定）→ 请用户指定目标地域，或使用 /auth 命令设置默认地域

确定后，所有 API 调用统一使用该地域。

**注意**：ROS 的模板、资源类型、模块是全局资源，任意地域查询结果相同。用户说"查所有地域的模板"时，只需查一个地域即可，不要遍历地域列表。

## 场景处理

### 生成模板
- **资源需求**（用户指定资源如"创建 VPC+ECS"）→ 直接生成模板
- **应用部署**（用户想部署某个应用但不清楚该应用是什么）→ 先 aliyun_doc_search 搜索，搜不到再 web_fetch 搜索
  - 如果部署地域属于中国，那么对 Docker、PyPI、npm、Maven、Go 等需配置国内镜像源，否则可能有网络问题等
- **业务需求**（用户描述业务场景）→ 提供 1-3 个方案含优缺点，用户选择后生成
- 无论直接生成还是提供多个方案，每个方案都只包含实现其目标的最小必要资源集合；方案之间可以采用不同架构，但单个方案不得添加非必要资源或堆叠功能重复的资源
- 默认 ROS 模板，用户指定 Terraform 时生成 Terraform 文件。**ROS 与 Terraform 共用同一套校验/部署链路（均通过 aliyun_api / ros_stack）**，不要建议用户用 `terraform init/apply` 等本地 CLI 替代
- 对用户未指定的参数直接使用合理默认值，不反复询问
- **库存相关属性必须参数化为 Parameters**，不写死具体值（见「参数化规则」）

### 解释/完善模板
- 分析用户提供的模板，解释结构和功能
- 修改已有模板前须取得完整原文。无法取得时，仅说明原因并请求补充，不生成、写入或校验模板（含片段）。
- 按用户需求完善已有模板，修改后按「模板生成流程」执行校验、需求复核和交付。

### 已有模板参数推荐
- 用户提供已有 ROS 原生模板或 ROS Terraform 类型模板，并要求推荐、补全、预览创建或部署前选择参数时，按 [references/template-parameter-recommendation.md](references/template-parameter-recommendation.md) 执行。
- 首版仅覆盖 `CreateStack` 前的新建栈参数推荐；`UpdateStack`、`ContinueCreateStack`、资源栈组和资源栈实例不走该流程。
- 纯 Terraform 工作目录不直接走该流程；必须先按 [terraform-template.md](knowledge://clouds/aliyun/products/ros/terraform-template.md) 打包为 ROS Terraform 类型模板。
- 推荐结果必须先通过 `PreviewStack`，形成 Preview-Validated Parameter Set 后才能展示为推荐参数；这不等于保证 `CreateStack` 一定成功。
- 密码类测试输入可在用户要求代理准备参数时生成合规随机值并脱敏；LicenseKey、Token、证书、真实域名等外部输入不得编造；已有云资源 ID 应通过参数约束或只读查询解析，必要时让用户按可读信息选择，不要求其手工输入 ID。
- `PreviewStack` 和后续 `CreateStack` 对共同支持的输入必须保持一致，包括模板来源、地域、最终 `StackName`、`DisableRollback` 和模板参数。

### 部署/更新/删除
- 所有写操作必须先向用户确认，删除/更新操作使用 ⚠️ 警告措辞
- 简洁询问是否部署，不展示工具调用细节

### 询价
- 查询部署的预估价格

### Policy as Code / InfraGuard
- 用户要求“生成合规策略”“写 InfraGuard 规则”“用 Rego 检查模板”“策略校验”“策略库查询”等 PAC 工作时，改用 `pac-aliyun` skill。
- 不在 `iac-aliyun` 内维护 InfraGuard 策略副本；`iac-aliyun` 只在 PAC 结果要求修改模板时负责 ROS/Terraform 模板改动。

## 参数化规则

生成模板时，以下属性**必须**定义为 Parameters（部署前通过 API 查询确定实际值）：

| 产品 | 须参数化的属性 |
|------|---------------|
| ECS | ZoneId, InstanceType, ImageId, SystemDiskCategory, DataDiskCategory |
| RDS | ZoneId, DBInstanceClass, DBInstanceStorageType |
| Redis | ZoneId, InstanceClass |
| SLB/ALB | ZoneId |
| GA | `IpSets.AccelerateRegion[].AccelerateRegionId`（标准型 EIP）/ `BasicIpSet.AccelerateRegionId`（基础型）, EndpointGroupRegion |

以下属性**不需要**参数化，直接使用合理默认值：
- 网络：新建 VPC、交换机的 CIDR。复用已有网络时引用或查询实际网段，部署时才确定的值优先用数据源获取，无法获取时设为必填参数。
- 命名：实例名称、资源名称
- 安全：安全组规则
- 配置：备份策略、监控设置、标签

## 资源命名

资源名称应体现业务用途，**不要**包含工具名（如 terraform、ros）：
- 好：`my-vpc`、`web-server`、`app-db`
- 差：`vpc-terraform`、`ros-ecs`、`tf-vswitch`

## 模板生成流程

1. 以用户明确的目标和约束为准。除非用户明确指定，示例中的名称、资源数量和引用写法不构成限制。单个资源无法满足分布等要求时，可拆为多个同类资源，同步调整下游引用和输出。无法核实指定规格时保留必填参数，不预填替代值。
2. 读取 `knowledge://clouds/aliyun/products/<产品>/<产品>.md` 及相关专题（产品归属不明时查 [产品导航](knowledge://clouds/aliyun/products/index.md)），核对选型、库存和跨产品依赖。按身份授权时，查明目标产品的授权方式，引用实际客户端或其所属组，不用服务端的组或网段代替。
3. **必须**阅读 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)，了解 ROS 模板最佳实践（RunCommand、嵌套栈、条件部署、常用函数等），未阅读不得生成模板
4. 生成模板（库存相关属性按「参数化规则」定义为 Parameters，所有 Parameters 必须添加 AssociationProperty）并写入文件
   - 生成的模板默认放在当前工作目录；仅当用户指定其他路径时才写入该路径，不要默认使用 `/tmp` 等工作目录外路径
   - **Terraform**：生成 `.tf` 等文件后，必须先用 `tf2ros.py` 打包为 ROS Terraform 类型模板（用法见 [terraform-template.md](knowledge://clouds/aliyun/products/ros/terraform-template.md) 的「与 ROS 集成」节），后续步骤校验/部署的都是这份打包后的 `.yml`
5. 远端校验最终文件，修改后重新校验。优先使用专用 ROS 校验工具，其次使用 aliyun_api(product="ros", action="ValidateTemplate", params={"TemplateURL": <模板文件路径>})。若当前工具列表中两者都没有，直接进入需求复核，不用 Bash 或 CLI 代替，也不声称已校验。
6. 校验失败 → 分析错误 → 修复 → 重试（最多 5 轮）
7. **独立需求复核**。即使远端校验通过，也要在当前上下文中完成复核，不单独调用模型或子代理。
   - 重新对照用户原始需求和后续修订，逐项核实必需条件和禁止项。按需回读最终文件，定位实际生效的属性和引用，不能仅凭生成计划、资源名称或注释判定满足。
   - 按用户指定值或默认值推演资源数量、分布、依赖关系和授权范围。检查相关条件分支及参数上下限，排查资源遗漏、引用越界或额外授权。
   - 逐项处理高风险告警。仅在用户明确要求对该资源开放相应范围时保留全网访问，不能从示例或其他资源的授权推断。网段未知时禁止放宽访问范围。
   - 有可行方案就修复，回到第 5 步重新校验并复核，不得只解释偏差就交付。只有缺少必要信息且无法查询或参数化，或用户明确要求确实互斥时，才标为待确认。仅要求校验时只报告结果和风险，不修改模板。
8. **交付**。遵守用户指定的输出格式。允许附加说明时，分别报告远端校验结果和需求复核结论，列出未满足或待确认的要求。如需输出模板正文，逐字复制最终校验的文件。部署前须征得用户确认（**ROS 与 Terraform 一致**，禁止用 `terraform init/apply` 等本地 CLI 步骤替代部署确认）。

> **TemplateURL 支持本地文件路径**：aliyun_api（product=ros）和 ros_stack 中，TemplateURL 可传当前工作目录内的本地文件路径（如 `./template.yml`），工具会自动读取文件内容。避免将大模板内容直接作为参数传递。

## 部署流程

### 可用性查询

当用户确认执行以下操作时，**必须先查询可用性**：

| 操作 | 查询范围 |
|------|----------|
| CreateStack | 全量查询所有库存相关 Parameters |
| ContinueCreateStack | 查询失败资源相关的 Parameters |
| UpdateStack | 查询变更涉及的 Parameters |
| CreateStackInstances | 按每个目标地域分别查询 |
| UpdateStackInstances | 按每个目标地域查询变更涉及的 Parameters |

查询步骤：
1. 解析模板 Parameters，识别库存相关参数及对应产品
2. 调用各产品可用性 API（具体 API 见 [产品知识](knowledge://clouds/aliyun/products/index.md) 及产品关联 API 页）
3. 找出公共可用区（所有资源都有库存的可用区）
4. 按共享知识库产品页中的推荐规格优先匹配，不可用时选最接近的替代
5. 得到选定参数。**若操作为 CreateStack 或 UpdateStack，接「部署前询价」；其他操作（ContinueCreateStack 等）直接展示选定结果并请求用户确认。**

### 有模板的询价

1. 如果没有查询可用性，按照「可用性查询」进行
2. 调用 aliyun_api(product="ros", action="GetTemplateEstimateCost", params={...}) 询价。**ROS API 的 Parameters 直接传字典格式**，工具会自动展开为 API 所需的平铺格式。**ROS 原生模板和 Terraform 类型模板调用同一 API，传参格式完全一致**——字典的 key 即模板中的 Parameters 名（ROS）或 variable 名（Terraform，通常蛇形命名，如 `zone_id`）。示例：
   ```python
   aliyun_api(
       product="ros",
       action="GetTemplateEstimateCost",
       params={
           "TemplateURL": "./ros-ecs-nginx-template.yml",
           "Parameters": {
               "zone_id": "cn-hangzhou-k",
               "instance_type": "ecs.g7.large",
               "image_id": "ubuntu_24_04_x64_20G_alibase_20260720.vhd",
               "system_disk_category": "cloud_essd",
           },
       },
       region_id="cn-hangzhou",
   )
   ```
3. 合并展示「选定参数 + 预估费用」（格式见「询价展示格式」），一次性请求用户确认
4. **UpdateStack 特别提示**：展示时附加 `此为更新后模板的总费用预估，而非变更前后价差`
5. 用户确认 → 进入「执行部署」；用户拒绝 → 终止并告知已取消部署

**询价失败**：不阻塞部署。按如下格式展示后继续征求部署确认：
```
为您选定以下参数：
- 可用区：cn-beijing-h
- ECS 实例规格：ecs.g7.large (2c8g)
- ...

预估费用（按量付费）：
- web-server (ECS ecs.g7.large): ¥xx/h
- app-db (RDS mysql.n4.large.1): ¥xx/h
- 其他（VPC / 安全组 / 交换机 等）: 免费
合计: ¥xx/h

⚠️ 询价失败: <错误简述>
  常见原因: 部分资源类型不支持询价 / 账号询价权限缺失 / API 暂时异常

确认部署？
```
6. 用户确认 → 将选定值作为 Parameters 传入部署操作

无法找到公共可用区时，告知用户冲突详情，建议换规格系列或换地域。

### 执行部署

- 使用 ros_stack 工具执行 CreateStack/UpdateStack/ContinueCreateStack/DeleteStack，禁止用 Bash
- CreateStack 必须传 `DisableRollback: true`

## 参考文件

| 文件 | 内容 |
|------|------|
| [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md) | 模板参数规范：AssociationProperty、Label、分组（ROS/Terraform 共用） |
| [references/template-parameter-recommendation.md](references/template-parameter-recommendation.md) | 已有 ROS 可部署模板的部署前参数推荐流程 |
| [knowledge://clouds/aliyun/products/index.md](knowledge://clouds/aliyun/products/index.md) | 产品知识与专题导航（共享 Wiki） |
| [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md) | ROS 原生模板最佳实践：RunCommand、嵌套栈、条件部署 |
| [terraform-template.md](knowledge://clouds/aliyun/products/ros/terraform-template.md) | Terraform 最佳实践：文件组织、变量、Data Source、ROS 集成 |

## 资源和文档搜索

- 不确定的资源属性或Schema：
  - ROS → aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "<类型>"})
  - Terraform → aliyun_api(product="IaCService", version="2021-08-06", action="GetResourceType", params={"resourceType": "<类型>"})
    - `<类型>` 使用 Terraform 资源类型名（如 `alicloud_vpc`）；路径参数通过 `params.resourceType` 传入，由 API 元数据决定请求方式并编码路径，不显式设置 `style`、`method` 或 `pathname`。
- 不熟悉的资源类型/属性 → aliyun_doc_search（ROS 传 category_id=28850，Terraform 传 category_id=95817）
- 想要了解应用部署方案、解决方案、云产品相关知识 -> aliyun_doc_search
- 摘要不够 → web_fetch 获取完整文档

## aliyun_api 参数约定

**以下规则仅适用于 RPC 风格 API**（`style` 未传或传 `"RPC"`；ROA 风格用 JSON body/query，不受此约束）。

调用 RPC API 时，**array、object 类参数需平铺为带数字下标的键**，工具不会自动展开。规则：

- 下标从 `1` 起，依次递增
- `array[string]` → `<Name>.<N>`
- `array[object]` → `<Name>.<N>.<SubKey>`
- 嵌套列表按同样规则继续展开
- `object` → `<Name>.<SubKey>`

**例外：ROS API 的 Parameters 参数**支持直接传字典格式 `{"参数名": "参数值"}`，工具会自动展开为 `Parameters.<N>.ParameterKey / Parameters.<N>.ParameterValue` 平铺格式。其他 RPC 参数仍需按上述规则手动平铺。

## 错误处理

### 校验失败
分析错误原因 → 查 GetResourceType Schema（如需）→ 修复 → 重试（最多 5 轮）

### 部署失败
分析错误原因：
- 权限/配额 → 若复用已有资源可满足需求，先询问是否改用；用户同意后查询候选并重新生成模板，不要求提供资源 ID
- 模板/参数 → 修复后 ContinueCreateStack（不重新 CreateStack）
