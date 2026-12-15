# KMS 实例级网络与应用授权

为专属 KMS 实例限制私网访问来源，并把来源与应用权限绑定到密钥、凭据。返回[阿里云密钥管理服务 KMS](knowledge://clouds/aliyun/products/kms/kms.md)主入口。

## 何时采用

- 需要控制哪些私网来源可以访问 KMS 实例时，先创建 `ALIYUN::KMS::NetworkRule` 定义来源。
- 需要按应用授权访问实例内密钥或凭据时，用 `ALIYUN::KMS::Policy` 引用网络规则并声明权限与资源范围。
- 只是实例自身的 VPC/交换机绑定，用 `ALIYUN::KMS::Instance` 的 `Connection`；网络规则与应用授权是访问控制层面的补充。

## 网络规则

- `NetworkRuleName` 必填；`Description` 可选；`SourcePrivateIp` 是私网 IP 地址或私网网段列表，最多 800 项，不是单个字符串，也不是只支持 `/32` 单地址。见 [ALIYUN::KMS::NetworkRule](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kms-networkrule)。
- 该资源没有实例 ID 或实例名称属性；它与实例的关联由 Policy 的规则名称引用完成。返回属性只有 `Description` 和 `SourcePrivateIp`，不返回规则名称。
- `SourcePrivateIp` 只覆盖私网来源限制，不能替代 Policy 的 key/secret 授权，也不能用于公网来源控制。

## 应用授权

- `ALIYUN::KMS::Policy` 必填 `AccessControlRules`、`KmsInstanceId`、`PolicyName`、`Permissions`、`Resources`，`Description` 可选。见 [ALIYUN::KMS::Policy](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kms-policy)。
- `AccessControlRules` 包含 `NetworkRules` 字符串列表，最多 40 项；列表元素是已创建或已有 NetworkRule 的名称，不是 CIDR 列表，也不是规则 ID。
- `Permissions` 常见取值为 `RbacPermission/Template/CryptoServiceKeyUser`（密钥操作）与 `RbacPermission/Template/CryptoServiceSecretUser`（凭据操作），最多 2 项；完整取值见 [ALIYUN::KMS::Policy](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kms-policy)。
- `Resources` 是字符串列表，最多 30 项。密钥用 `key/${KeyId}` 或 `key/*`，凭据用 `secret/${SecretName}` 或 `secret/*`；不要把 ROS 逻辑 ID 或资源对象本身填入该列表。
- `KmsInstanceId` 指定策略作用域，指向已有或同栈 `ALIYUN::KMS::Instance` 的 `InstanceId`。返回属性包括 `Description`、`AccessControlRules`、`PolicyName`、`Permissions`、`KmsInstanceId`、`Resources`。

## 组合与依赖

- 先建 `ALIYUN::KMS::NetworkRule`，再建 `ALIYUN::KMS::Policy`；Policy 通过规则名称引用，无法从 NetworkRule 的返回属性取名称。规则名应来自参数或已声明值，必要时用 `DependsOn` 保证创建顺序。
- 同栈使用实例时，`KmsInstanceId` 用 `Fn::GetAtt` 引用 Instance 的 `InstanceId`；复用已有实例时传入已核实 ID。

## 易错边界

- 不要把 `SourcePrivateIp` 写成字符串，或把 `AccessControlRules` 写成 CIDR 列表；两者的数据形态不同。
- 实例级 `ALIYUN::KMS::Policy` 与 `ALIYUN::KMS::Key` 的内联 `Policy` 是不同机制，字段与作用域不可互换；Policy 也不替代 RAM 授权。
- `Permissions` 与 `Resources` 取值须与官方文档逐字一致，不要凭记忆扩展枚举。
- 本页只整理模板侧访问控制与依赖顺序；账号权限、网络连通性、库存与部署结果须另行验证。
