# 配置 SAG 访问控制

## 何时采用

- 需要为 SAG 流量建立集中管理、可复用的访问控制时，创建 `ALIYUN::SAG::ACL`。该资源只创建访问控制对象；规则内容和作用实例由后续资源决定。
- 已有 ACL 已满足策略要求时，复用调用方提供的 `AclId` 配置规则或绑定，避免重复创建载体并造成多套规则漂移。
- 本次部署需要独立规则集，或 ACL 生命周期需要随栈管理时，同栈创建 `ALIYUN::SAG::ACL` 并引用其输出。
- 仅创建 `ALIYUN::SAG::App` 不要求先创建 ACL；两者是否同时出现由业务管控方案决定。

## 依赖与顺序

1. 创建或复用 ACL。同栈创建时，通过 `ALIYUN::SAG::ACL` 的输出属性 `AclId` 引用访问控制实例，不要把 `Name` 当作实例 ID。
2. 添加规则时使用 `ALIYUN::SAG::ACLRule`，其必填属性 `AclId` 引用 ACL 实例；规则方向、策略、网段、端口与协议等语义字段以[官方 ACLRule schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sag-aclrule)为准。该资源输出 `AcrId`，可用于规则级跟踪。
3. 需要让 ACL 作用于网关实例时，使用 `ALIYUN::SAG::ACLAssociation` 绑定，同时提供必填的 `SmartAGId` 与 `AclId`；绑定关系见[官方 ACLAssociation schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sag-aclassociation)。
4. 若网关实例来自 SAG APP，可引用 `ALIYUN::SAG::App` 的 `SmartAGId` 输出；复用已有实例时，由调用方提供实例 ID。绑定资源没有返回值，依赖由输入 ID 的引用顺序表达。

## 配置决策

- `Name` 是 ACL 的必填属性：长度为 2~128 个字符，必须以字母或中文开头，可包含数字、点号（`.`）、下划线（`_`）和短横线（`-`），且不能以 `http://` 或 `https://` 开头；约束来自[官方 ACL schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sag-acl)。
- ACL 名称只影响可读性和控制台识别，不决定规则方向、策略或绑定对象；规则语义在 `ALIYUN::SAG::ACLRule` 中配置。
- 条件创建 ACL 时，资源与引用 `AclId` 的输出或后续资源应保持同一条件，避免资源被环境跳过后仍尝试取属性。
- 复用存量 ACL 或规则前，先核对官方控制台、API 或对应 ROS 资源能力；`ALIYUN::SAG::ACL` 用于创建访问控制对象，不覆盖所有存量管理操作。

## 容易踩的坑

- 不要把 `Direction`、`SourceCidr`、`DestCidr`、`Policy` 等规则字段写进 `ALIYUN::SAG::ACL` 的 `Properties`；它们属于 `ALIYUN::SAG::ACLRule`。
- 不要因 ACL 与 App 同属 SAG 就假定 App 自动挂载 ACL；绑定必须由 `ALIYUN::SAG::ACLAssociation` 或等价官方操作完成。
- `ALIYUN::SAG::ACLAssociation` 没有输出属性；不能从绑定资源反查实例 ID 或 ACL ID。
- 仅创建 ACL 并输出 `AclId` 不代表访问控制生效；还需规则和网关实例绑定。
- 未覆盖字段不要按 API、SDK 或控制台参数名推断 ROS 属性层级，先查询官方资源 schema。
