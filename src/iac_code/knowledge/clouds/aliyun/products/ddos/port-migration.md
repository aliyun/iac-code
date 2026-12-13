# 迁移高防端口转发规则与保护既有资源

返回产品入口：[DDoS 防护](knowledge://clouds/aliyun/products/ddos/ddos.md)。本页适用于 `ALIYUN::DDoSPro::Port`（高防端口转发规则）的配置迁移与源站变更；属性类型、必填项与输出属性见产品入口，此处不重复。

## 何时采用

- 高防实例上已人工配置并生效的转发规则要改由 ROS 资源栈统一管理（迁移接管）；
- 需要修改既有规则的任一属性（换源站 IP、改源站端口、改转发端口、换协议、换所属实例）；
- 需要评估一次模板变更对现网转发连续性的影响。
- 不适用：仅改写引用或参数接线、属性解析后取值不变的模板调整（判断口径见下节），无需按本页流程评估替换与保留。

## 核心事实：五个属性均不可更新，改属性即替换

[官方 Port 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ddospro-port)属性表的「允许更新」列逐项为否：

- `FrontendProtocol`（必填）：允许更新为否，变更转发协议只能替换；
- `InstanceId`（必填）：允许更新为否，变更所属高防实例只能替换；
- `RealServers`（必填）：允许更新为否，变更源站 IP 列表只能替换；
- `FrontendPort`（可选）：允许更新为否，变更转发端口只能替换；
- `BackendPort`（可选）：允许更新为否，变更源站端口只能替换。

结论：该资源没有任何原地更新路径，「允许更新=否」对可选属性同样成立；不要以为「只改源站 IP」就能原地生效。判断变更方式的方法就是读官方属性表的「允许更新」列：为否的属性一律按替换评估，规划中断窗口与回退路径，不要在业务高峰直接改模板提交并假设原地生效。

替换更新的语义（[如何替换更新资源](https://help.aliyun.com/zh/ros/user-guide/perform-a-replacement-update-for-a-stack-resource)）：属性不支持直接修改时，删除资源后重新创建，资源物理 ID 会发生变化；且需显式开启——控制台更新资源栈流程中的「启用替换更新」，或 `UpdateStack` API 的 `ReplacementOption` 参数（设为 `Enabled`，见 [UpdateStack](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-updatestack)）。模板文本不变、仅修改传入的参数值同样可能触发替换更新（官方替换更新示例即只改参数值）；反之，只把属性从引用参数 A 改为引用参数 B 一类的写法改写，若解析后的取值不变，不能仅凭模板文本差异断定会发生替换。官方资料未公开更改集的判定细节，本次是否真的发生替换、影响面多大，一律以更改集预览为准；转发规则删除重建期间存在转发中断窗口，转发连续性不由 ROS 保证，不要假设零中断。

## 纳管既有规则：导入优先于新建

直接在模板里声明一条与现网相同的规则并创建资源栈，ROS 会**新建**规则而不是「认领」既有规则；同实例、同前端协议、同转发端口时新旧规则能否并存或冲突未核实，先在非生产环境验证，或按「切走流量 → 清理旧规则 → 栈创建新规则」安排迁移窗口，不要在现网直接执行。

要把既有规则纳入栈管理且不删旧建新，走资源导入/资源纳管：

- [将现有资源导入资源栈](https://help.aliyun.com/zh/ros/user-guide/import-an-existing-resource-to-a-stack)：官方注意事项明确，模板中的资源必须包含 `DeletionPolicy` 属性，否则导入不成功；官方建议设为 `Retain` 防止误删除。导入还需提供待导入资源的标识符属性值（见该文档「获取待导入资源的标识符属性」）。
- 批量纳管可用[资源纳管场景](https://help.aliyun.com/zh/ros/user-guide/use-a-scenario-to-manage-resources)：按标签、资源组或指定资源筛选既有资源，以资源导入方式创建资源栈统一管理。
- `ALIYUN::DDoSPro::Port` 是否在资源导入支持范围内、其标识符属性是什么，均未核实；导入前按官方导入文档核对支持的资源类型清单与标识符属性获取方式，不要默认该类型可导入。
- 纳管模板属性必须与现网规则逐项一致（所属实例、前端协议/端口、源站端口、源站 IP 列表；端口按字符串写入），避免纳管后的首次更新就因属性差异触发替换。

## 两种模板写法：保护既有规则 vs 直接替换

`DeletionPolicy` 是 ROS 通用资源属性，写在资源定义内与 `Type`/`Properties` 同层，不写入 `Properties`。官方语义（[资源（Resources）](https://help.aliyun.com/zh/ros/user-guide/resources)）：取值 `Retain` 时，删除资源栈或从栈中移除资源会保留资源本身；取值 `Delete` 时随之删除。调用 `DeleteStack` 时，`Retain` 的资源不论是否列入 `RetainResources` 参数都会保留；`Delete` 的资源是否保留由 `RetainResources` 是否列入决定。不设置 `DeletionPolicy` 时默认为 `Delete`（[从资源栈中移除资源](https://help.aliyun.com/zh/ros/user-guide/remove-a-resource-from-a-stack)）。

写法 A：声明保留保护（最短局部片段，名称为占位符，属性按现网规则逐项填写，端口取值为常见示例）：

```json
"PortRule": {
  "Type": "ALIYUN::DDoSPro::Port",
  "DeletionPolicy": "Retain",
  "Properties": {
    "InstanceId": { "Ref": "InstanceIdParam" },
    "FrontendProtocol": "tcp",
    "RealServers": { "Ref": "RealServersParam" },
    "FrontendPort": "80",
    "BackendPort": "8080"
  }
}
```

选择条件：现网规则承载业务，删栈或从栈移除资源时不得删除转发规则；或准备走资源导入纳管（导入必须带 `DeletionPolicy`）。边界：

- `Retain` 的官方语义覆盖的是删栈/移除资源场景；官方文档未写明更新替换时旧规则是否保留，不要假设 `Retain` 能保住更新替换过程中的旧规则，它也不会把「不允许更新」变成原地更新。替换前用更改集预览更新影响，并安排业务窗口。
- 被保留的规则脱离栈管理，后续变更与清理需人工负责，应登记台账、在新规则稳定后按计划清理，避免孤儿规则与重复转发配置。
- 是否声明 `Retain` 取决于删栈/移除资源时是否必须保住这条规则（或是否走导入纳管），与模板文本是否被改写无关；只做引用改写、用户未要求保护时不要自行新增 `DeletionPolicy` 等字段。

写法 B：直接替换（省略 `DeletionPolicy` 即默认 `Delete`，或显式声明 `"DeletionPolicy": "Delete"`）：

```json
"PortRule": {
  "Type": "ALIYUN::DDoSPro::Port",
  "Properties": {
    "InstanceId": { "Ref": "InstanceIdParam" },
    "FrontendProtocol": "tcp",
    "RealServers": { "Ref": "RealServersParam" },
    "FrontendPort": "80",
    "BackendPort": "8080"
  }
}
```

选择条件：规则尚未承载流量、测试/预发环境，或已安排维护窗口、流量已切走、可接受短暂转发中断的现网变更；也可并行迁移——先用不同转发端口建新规则，验证后再切流量删旧规则。风险：删旧建新之间存在转发中断窗口；规则随栈删除/移除一并删除。

## 变更流程防护

- 先预览后执行：[使用更改集更新资源栈](https://help.aliyun.com/zh/ros/user-guide/create-a-change-set)——更改集在更新生效前预览是否会删除或替换关键资源，只有更改集执行成功后更新才真正生效。确认替换范围后，再在更新流程中显式开启替换更新。
- 不能依赖资源栈策略拦截替换：栈策略中的 `Update:Replace` 目前为保留功能、暂不支持（[如何使用资源栈策略](https://help.aliyun.com/zh/ros/user-guide/stack-policies)）。保护现网规则应走写法 A 与变更流程控制，而不是栈策略。

## 变更前后核对清单（转发连续性）

变更前：

1. 从高防控制台端口接入（转发规则）页面或 API 逐条记录现网规则基线：所属实例、前端协议、转发端口、源站端口、源站 IP 列表，作为核对与回退依据。
2. 逐项核对模板属性取值与现网记录一致，确认接管时没有意外差异；敏感源站列表经参数传入。
3. 按官方「允许更新」列确认本次哪些属性会变，全部按替换评估，评估中断窗口并避开业务高峰。
4. 选定保护路径：纳管走资源导入（先核对类型支持与标识符属性）；需保留声明 `DeletionPolicy: Retain`；可接受中断走直接替换，确认维护窗口、回滚方案与旧规则处理方式。
5. 创建更改集预览更新影响，确认替换范围与是否波及其他资源；未经预览不直接执行更新。

变更后：

6. 逐项核对转发规则仍存在且五个属性取值与预期一致（替换后物理 ID 可能变化，以配置内容核对为准）；需要输出转发端口时用 `Fn::GetAtt` 取 `FrontendPort`。
7. 从业务侧验证流量经高防实例的前端协议/端口持续转发到预期源站；如有中断，复核替换窗口与恢复时间。
8. 处置旧规则：替换场景确认旧规则已删除；保留场景把旧规则登记为人工管理，确认新规则稳定后人工清理并记录结果，避免重复转发或配置漂移。
9. 确认资源栈状态正常、无其他资源被意外替换；留存本次变更的预览与核对记录以备回退。

## 边界与未核实事项

- 本类型的资源导入支持范围与标识符属性、替换更新过程中旧资源处理的细节、同前端协议+端口新旧规则并存行为，已核实资料未覆盖；使用前查对应官方文档，不得推断。
- 属性类型、取值范围与输出属性见[产品入口](knowledge://clouds/aliyun/products/ddos/ddos.md)与[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ddospro-port)。
