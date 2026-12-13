# 迁移存量 SAG 访问控制配置

## 何时采用

- 企业要把控制台或手工维护的 SAG 访问控制（ACL 载体、规则、网关绑定）迁移进 ROS 模板栈时，用本页决定复用还是重建、如何切换引用、如何保护既有访问控制。ACL、规则与绑定的创建顺序和依赖见[配置 SAG 访问控制](knowledge://clouds/aliyun/products/sag/access-control.md)。

## 复用还是重建：取舍清单

- 继续引用存量 `AclId`：调用方能提供稳定的 `AclId`，且载体生命周期不需要随栈管理时，不新建 `ALIYUN::SAG::ACL`，避免重复载体。规则是否入栈分两种情况：
  - 存量规则集已满足策略：规则一并沿用，不要在栈内重建同内容规则。创建 `ALIYUN::SAG::ACLRule` 是在该 `AclId` 下新增规则并返回新的 `AcrId`，不是认领存量规则；重复创建会占用单个 ACL 50 条规则的配额，后续改动还会造成栈内与存量两套规则漂移（配额与匹配语义见[配置 SAG 访问控制](knowledge://clouds/aliyun/products/sag/access-control.md)）。此时栈内至多按需表达绑定；对已存在的绑定重复执行关联的行为未核实，执行前查官方 ACLAssociation 定义与 `AssociateACL` API。
  - 只沿用载体、规则需随栈管理：在栈内创建 `ALIYUN::SAG::ACLRule` 引用存量 `AclId`，创建前用[配置 SAG 访问控制](knowledge://clouds/aliyun/products/sag/access-control.md)的查询入口核对存量规则，避免语义重复与配额超限；`ALIYUN::SAG::ACLAssociation` 同样显式引用该 ID。
- 栈内重建载体：需要独立规则集、载体生命周期随栈创建销毁，或存量对象无法提供可引用的 ID 时，新建 `ALIYUN::SAG::ACL`，并在新 `AclId` 下重建规则、改指绑定。
- 改名不是重建：[官方 ACL schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sag-acl) 标注 `Name` 允许更新。仅调整名称是对既有 ACL 的原地更新，`AclId` 不变，既有规则与绑定无需改指，不要为改名走重建路径；重建会产生新的 `AclId`，是与改名不同的操作，先区分再动手。
- 只改规则内容也是更新：[官方 ACLRule schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sag-aclrule) 标注 `Direction`、`SourceCidr`、`DestCidr`、`SourcePortRange`、`DestPortRange`、`Policy`、`IpProtocol`、`Priority`、`Description` 允许更新，只有 `AclId` 不允许更新。迁移中只是调整网段、端口、策略或优先级时，在既有规则上更新即可，不必重建规则，更不必重建载体。
- 重建占用配额：新建载体会多占一个账号级 ACL 实例名额，规则条数也受单个 ACL 上限约束（限额见[配置 SAG 访问控制](knowledge://clouds/aliyun/products/sag/access-control.md)）；这也是不要为改名或改规则内容而重建的理由。
- 存量 ACL 与既有规则能否直接纳入栈管理（如资源导入）未在所给资料中核实；采用前查官方 ROS 相应能力文档与资源 schema，不要臆造接管方式。

## 重建后的引用迁移

- 规则与绑定都按输入的旧 `AclId` 显式引用载体，不会自动跟随新载体：`ALIYUN::SAG::ACLRule` 必填 `AclId`，`ALIYUN::SAG::ACLAssociation` 必填 `AclId` 与 `SmartAGId`（必填字段清单见[配置 SAG 访问控制](knowledge://clouds/aliyun/products/sag/access-control.md)）。
- 规则侧：[官方 ACLRule schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sag-aclrule) 标注 `AclId` 不允许更新，而方向、策略、网段、端口、协议等语义字段允许更新（见上节）。因此调整策略内容可以在原规则上更新，换载体却不能靠改 `AclId` 完成，必须在新 `AclId` 下新建规则资源。
- 绑定侧：[官方 ACLAssociation schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sag-aclassociation) 标注 `SmartAGId` 与 `AclId` 均必填、均不允许更新，且该资源没有返回值。改指绑定同样不是原地更新，要在模板中用指向新 `AclId` 的绑定资源表达目标状态，也不能从绑定资源反查实例 ID 或 ACL ID。
- 重建后必须在新 `AclId` 下重建规则，并把绑定的 `AclId` 改指新 ID。只建新载体不改引用时，新载体空置（无规则、无绑定），旧策略仍作用在原绑定上，访问控制并未迁移。
- 网关实例不变时 `SmartAGId` 沿用原值，需要改指的只是 `AclId` 一侧的显式引用；逐项核对规则和绑定，不要遗漏其中一类。
- 重建规则按存量逐条对齐，不是字段抄写：显式保留存量的 `Priority`，并保持同优先级规则原有的配置先后（取值范围、默认值与匹配语义见[配置 SAG 访问控制](knowledge://clouds/aliyun/products/sag/access-control.md)）；省略 `Priority` 会落到默认值而与存量优先级不一致，字段看似一致、实际匹配结果已变。规则 `Name` 的命名约束与 ACL 载体不同，见[配置 SAG 访问控制](knowledge://clouds/aliyun/products/sag/access-control.md)。
- 修改这些不允许更新的 ID 究竟触发替换、报错还是需要先解除绑定，本页未核实，执行前查上述官方资源定义与 ROS 更新、删除行为文档，不要推断。

## 先建后切的保护顺序

1. 先建新载体与规则：创建新 `ALIYUN::SAG::ACL`，在新 `AclId` 下重建 `ALIYUN::SAG::ACLRule`，逐条核对方向、策略、网段、端口与协议等语义字段与目标策略一致；此步不动旧载体、旧规则和现有绑定。
2. 再切绑定并核实：把 `ALIYUN::SAG::ACLAssociation` 的 `AclId` 指向新 ID。一个网关实例只能关联 1 个 ACL（配额见[配置 SAG 访问控制](knowledge://clouds/aliyun/products/sag/access-control.md)），绑定是排他动作，不能新旧载体并行绑定；切换前必须确认新载体规则已建齐，把绑定切到规则为空的载体等同于放行全部流量。切换后用[配置 SAG 访问控制](knowledge://clouds/aliyun/products/sag/access-control.md)的查询入口核实：`DescribeACLAttribute` 看新载体下的规则，`DescribeSmartAccessGatewayAttribute` 看网关当前绑定的 `AclId` 是否已是新 ID。
3. 核实通过前保留旧访问控制及其规则：旧 ACL 与规则是切换前实际生效的策略和回退依据；不要把“建新”与“退役旧载体”放在同一步。受单绑定限额约束，回退不是新旧双绑定并行，而是保留旧载体与规则，核实失败时把绑定重新指回旧 `AclId`。判断能否退役旧载体的依据是网关侧绑定与规则生效结果已核实，而不是新资源创建成功。
4. 退役旧载体：删除旧 ACL、旧规则或替换绑定对存量规则的影响未在本页核实，执行前查[官方 ACL schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sag-acl)、[ACLRule schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sag-aclrule)、[ACLAssociation schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sag-aclassociation)确认删除与替换语义及影响，不要据此推断。

## 容易踩的坑

- 为改名重建载体：徒增新 `AclId`，所有显式引用都要改指，还引入切换风险；官方标注 `Name` 允许更新，改名走更新即可。
- 只建新 ACL，不重建规则、不改绑定：新载体空置，旧策略仍在原绑定上。
- 假设规则或绑定自动跟随新 ID：两者都按输入 ID 显式引用，必须逐项改指。
- 复用规则已配齐的存量 ACL 时又在栈内重建同内容规则：每条都会新增并占用配额，后续维护形成两套规则漂移；规则集已满足策略时只引用 ID，不重复创建。
- 把改指 `AclId` 当成原地更新：规则与绑定的 ID 属性官方标注不允许更新，按更新预期编排会与实际替换或报错行为不符。
- 把绑定切到规则未建齐的新载体：未命中任何规则时默认允许流量通过，等于放开全部流量。
- 以为新旧 ACL 可以同时绑定同一网关做灰度：单个实例只能关联 1 个 ACL（无法调整），切换与回退都是排他动作。
- 重建规则时漏写 `Priority` 或打乱同优先级规则的配置先后：字段看似一致，实际匹配结果已变。
- 新建与删除同一步执行：核实前失去回退依据，可能造成网关访问控制中断。

返回产品入口：[智能接入网关 SAG 产品入口](knowledge://clouds/aliyun/products/sag/sag.md)。
