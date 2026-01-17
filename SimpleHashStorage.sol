
// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

/// @title A simple smart contract to compute and store a Keccak-256 hash of an input string.
contract SimpleHashStorage {
    // A mapping to store hashes, with a unique number (uint256) as the key.
    mapping(uint256 => bytes32) private hashHistory;
    
    // A counter to keep track of the number of hashes stored.
    uint256 private hashCount;

    /// @notice Computes a Keccak-256 hash of the input string and stores it on-chain.
    /// @dev This is a transaction that costs gas.
    /// @param _data The input string to be hashed.
    function setHash(string calldata _data) public {
        // Increment the counter to get the next unique key.
        ++hashCount;
        // The `keccak256` function is a built-in cryptographic hash function in Solidity.
        // We first convert the string to bytes before hashing it.
        hashHistory[hashCount] = keccak256(abi.encodePacked(_data));
    }

    /// @notice Retrieves a specific hash from the history.
    /// @dev This is a view function, so it's a free read-only operation.
    /// @param _id The unique number of the hash to retrieve.
    /// @return The stored hash as a bytes32 value.
    function getHash(uint256 _id) public view returns (bytes32) {
        return hashHistory[_id];
    }
    
    /// @notice Retrieves the most recently stored hash.
    /// @dev This is a view function, so it's a free read-only operation.
    /// @return The latest stored hash as a bytes32 value.
    function getLatestHash() public view returns (bytes32) {
        return hashHistory[hashCount];
    }
    
    /// @notice Retrieves the total number of hashes stored.
    /// @dev This is a view function, so it's a free read-only operation.
    /// @return The total number of hashes stored.
    function getHashCount() public view returns (uint256) {
        return hashCount;
    }
    
    /// @notice Retrieves all stored hashes in a dynamic array.
    /// @dev This is a view function, so it's a free read-only operation.
    ///      Be careful with a large number of hashes, as this could be expensive on a mainnet.
    /// @return An array containing all stored hashes.
    function getAllHashes() public view returns (bytes32[] memory) {
        bytes32[] memory allHashes = new bytes32[](hashCount);
        for (uint i = 1; i <= hashCount; i++) {
            allHashes[i - 1] = hashHistory[i];
        }
        return allHashes;
    }
}
